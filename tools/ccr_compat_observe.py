#!/usr/bin/env python3
"""Observe which CCR mode the installed Claude Code runs on this host (host-interop Phase 1, plan 01-02).

    python tools/ccr_compat_observe.py --out PATH

policy.ts is the single authority for the compatibility rule. This tool never
re-implements it: it copies a policy.ts into a scratch dir, checks the copy's
sha256 against the source, and lets node import the COPY and answer. If node is
missing or too old, or strip-types rejects the file, the verdict is BLOCKED.
There is no Python fallback that computes the policy.

Read-only against ~/.claude. The only claude subcommand ever spawned is
`claude --version`. Node imports a scratch copy, never the file in place.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCHEMA = "ccr-compat-observe/1"

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.expanduser("~")
CLAUDE_DIR = os.path.join(HOME, ".claude")
CCR_DIR = os.path.join(CLAUDE_DIR, "ccr")
ACTIVE_POLICY = os.path.join(CCR_DIR, "active", "hooks", "policy.ts")
WORKTREE_POLICY = os.path.join(REPO, "mods", "cpp-cognitive-runtime", "hooks", "policy.ts")
FALLBACK_CLAUDE = os.path.join(HOME, ".local", "bin", "claude.exe")
FALLBACK_NODE = r"C:\Program Files\nodejs\node.exe"

MIN_NODE = (22, 6)
SUBPROCESS_TIMEOUT_S = 30
STRIP_FLAG = "--experimental-strip-types"
TRANSFORM_FLAG = "--experimental-transform-types"

_VERSION_RE = re.compile(r"(?<![\d.])(\d+\.\d+\.\d+)(?![\d.])")
_NODE_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)")

# Runs inside node. The module URL and the version arrive as process arguments,
# never interpolated into this text. Every value printed comes from policy.ts.
_NODE_SCRIPT = """
const [url, version] = process.argv.slice(1);
const m = await import(url);
const compatible = m.COMPAT.includes(version);
const cs = m.compatStatus(version, compatible, m.DEFAULT_MODES);
const effective = m.effectiveModes(m.DEFAULT_MODES, compatible, false);
console.log(JSON.stringify({ compatible, status: cs.status, shadowed: cs.shadowed, effective, compat: m.COMPAT }));
"""


# ------------------------------------------------------------------ helpers

def tokenise(text: str) -> str:
    """Replace the home directory with ~ and normalise slashes, so reports carry no user path."""
    home = HOME.replace("\\", "/")
    out = str(text).replace("\\", "/")
    return re.sub(re.escape(home), "~", out, flags=re.IGNORECASE)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def make_row(row_id: str, verdict: str, reason: str, data: dict | None = None) -> dict:
    return {"id": row_id, "verdict": verdict, "reason": reason, "data": data or {}}


def _run(cmd: list[str], cwd: str | None = None, env: dict | None = None) -> subprocess.CompletedProcess | None:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=SUBPROCESS_TIMEOUT_S, cwd=cwd, env=env, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        return None


# ------------------------------------------------------------- host version

def find_claude() -> str | None:
    return shutil.which("claude") or (FALLBACK_CLAUDE if os.path.exists(FALLBACK_CLAUDE) else None)


def claude_version() -> str | None:
    """Dotted triple from `claude --version`, or None. Never spawns another claude subcommand."""
    exe = find_claude()
    if exe is None:
        return None
    proc = _run([exe, "--version"])
    if proc is None or proc.returncode != 0:
        return None
    m = _VERSION_RE.search(proc.stdout or "")
    return m.group(1) if m else None


# --------------------------------------------------------------------- node

def find_node() -> str | None:
    return shutil.which("node") or (FALLBACK_NODE if os.path.exists(FALLBACK_NODE) else None)


def node_version_info() -> tuple[str, tuple[int, int, int]] | None:
    """(node path, version triple) when node is present AND new enough for strip-types, else None."""
    exe = find_node()
    if exe is None:
        return None
    proc = _run([exe, "--version"])
    if proc is None or proc.returncode != 0:
        return None
    m = _NODE_RE.match((proc.stdout or "").strip())
    if not m:
        return None
    triple = (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return (exe, triple) if triple[:2] >= MIN_NODE else None


def _node_env() -> dict:
    env = dict(os.environ)
    env.pop("NODE_OPTIONS", None)
    return env


def _node_eval(node: str, flag: str, url: str, version: str, cwd: str) -> subprocess.CompletedProcess | None:
    cmd = [node, flag, "--input-type=module", "-e", _NODE_SCRIPT, "--", url, version]
    return _run(cmd, cwd=cwd, env=_node_env())


def policy_verdict(policy_path: str, version: str) -> dict:
    """Verdict for `version` computed by policy.ts itself, executed by node on a hashed scratch copy.

    Returns verdict OBSERVED with compatible/status/shadowed/effective/compat, or BLOCKED with a reason.
    """
    result: dict = {"verdict": "BLOCKED", "policy_path": tokenise(policy_path), "version": version, "reason": ""}
    try:
        src = Path(policy_path).read_bytes()
    except OSError as exc:
        result["reason"] = f"cannot read policy file: {exc.__class__.__name__}"
        return result
    src_sha = hashlib.sha256(src).hexdigest()
    result["policy_sha256"] = src_sha
    info = node_version_info()
    if info is None:
        result["reason"] = f"node missing or older than {MIN_NODE[0]}.{MIN_NODE[1]} (strip-types unavailable); no Python fallback computes the policy"
        return result
    node, triple = info
    result["node_version"] = "v" + ".".join(map(str, triple))

    scratch = tempfile.mkdtemp(prefix="ccro-")
    try:
        copy = os.path.join(scratch, "policy.ts")
        with open(copy, "wb") as fh:
            fh.write(src)
        if sha256_file(copy) != src_sha:
            result["reason"] = "scratch copy sha256 differs from the source; refusing to evaluate"
            return result
        url = Path(copy).as_uri()
        flag_used = STRIP_FLAG
        proc = _node_eval(node, flag_used, url, version, scratch)
        if proc is not None and proc.returncode != 0:
            flag_used = TRANSFORM_FLAG  # one retry with the other flag, then BLOCKED (Regla 12)
            proc = _node_eval(node, flag_used, url, version, scratch)
        result["flag"] = flag_used
        if proc is None:
            result["reason"] = "node timed out or could not be spawned"
            return result
        if proc.returncode != 0:
            result["reason"] = "node failed to evaluate policy.ts: " + tokenise((proc.stderr or "").strip())[-400:]
            return result
        lines = [ln for ln in (proc.stdout or "").splitlines() if ln.strip()]
        try:
            got = json.loads(lines[-1])
        except (IndexError, ValueError):
            result["reason"] = "node printed no JSON verdict: " + tokenise((proc.stdout or "") + (proc.stderr or ""))[-300:]
            return result
        for key in ("compatible", "status", "shadowed", "effective", "compat"):
            if key not in got:
                result["reason"] = f"node verdict lacks {key}"
                return result
        result.update({k: got[k] for k in ("compatible", "status", "shadowed", "effective", "compat")})
        result["verdict"] = "OBSERVED"
        result["reason"] = f"computed by policy.ts under node {result['node_version']} ({flag_used})"
        return result
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


# ------------------------------------------------------------- COMPAT parse

_COMPAT_DECL = re.compile(r"^export const COMPAT\b", re.MULTILINE)
_COMPAT_LINE = re.compile(r"^export const COMPAT\s*=\s*\[(?P<body>[^\[\]\r\n]*)\]\s*;?[ \t]*\r?$", re.MULTILINE)
_QUOTED = re.compile(r"""\s*(?:'([^'\\]*)'|"([^"\\]*)")\s*""")


def read_compat(policy_path: str) -> list[str] | None:
    """COMPAT members as written in the file. None on any parse doubt; an empty array is [] (distinct)."""
    try:
        text = Path(policy_path).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None
    if len(_COMPAT_DECL.findall(text)) != 1:
        return None
    m = _COMPAT_LINE.search(text)
    if m is None:
        return None
    body = m.group("body").strip()
    if not body:
        return []
    parts = body.split(",")
    if parts[-1].strip() == "":
        parts = parts[:-1]  # one trailing comma is legal
    members: list[str] = []
    for part in parts:
        q = _QUOTED.fullmatch(part)
        if q is None:
            return None
        members.append(q.group(1) if q.group(1) is not None else q.group(2))
    return members


# -------------------------------------------------------------- state dir

_KEY_OK = re.compile(r"^[A-Za-z0-9_.-]{1,40}$")


def read_state_overrides(state_dir: str) -> dict:
    """Whether state/OFF exists and what state/modes.json holds (config, scalar values only)."""
    out: dict = {"off_exists": os.path.exists(os.path.join(state_dir, "OFF")), "modes_json_present": False,
                 "modes_json": None, "modes_json_unreadable": False}
    path = os.path.join(state_dir, "modes.json")
    if not os.path.exists(path):
        return out
    out["modes_json_present"] = True
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        out["modes_json_unreadable"] = True
        return out
    if isinstance(raw, dict):
        out["modes_json"] = {k: v for k, v in raw.items()
                             if _KEY_OK.match(str(k)) and isinstance(v, (str, int, float, bool)) and len(str(v)) <= 40}
    return out


# --------------------------------------------------------------- receipts

RECEIPT_FIELDS = ("ev", "version", "compatible", "effective", "verdict", "releaseId", "ts")
_EV_MARKERS = ('"ev":"start"', '"ev":"compat"')
_VER_OK = re.compile(r"^[0-9A-Za-z.+\-]{1,40}$")
_ID_OK = re.compile(r"^[\w.\-]{1,64}$")
_SURFACES = ("main", "subagent", "unit", "project")
_MODES_OK = ("enforce", "shadow", "off")
_MAX_LINE_PARSE = 4 * 1024 * 1024


def _new_version_bucket() -> dict:
    return {"starts": 0, "compatible_true": 0, "compatible_false": 0, "compatible_other": 0, "compat_shadow": 0,
            "release_ids": set(), "effective_maps": {}, "ts_min": None, "ts_max": None}


def _clean_effective(value) -> str | None:
    if not isinstance(value, dict):
        return None
    clean = {k: value[k] for k in _SURFACES if value.get(k) in _MODES_OK}
    return json.dumps(clean, sort_keys=True) if clean else None


def _receipt_files(state_dir: str, since_days: float) -> tuple[list[str], int, int]:
    """(newest-first paths inside the window, total files, files inside the window)."""
    import time

    root = os.path.join(state_dir, "receipts")
    cutoff = time.time() - since_days * 86400
    found: list[tuple[float, str]] = []
    total = 0
    try:
        repos = [e for e in os.scandir(root) if e.is_dir()]
    except OSError:
        return [], 0, 0
    for repo in repos:
        try:
            entries = list(os.scandir(repo.path))
        except OSError:
            continue
        for e in entries:
            if not e.name.endswith(".jsonl") or not e.is_file():
                continue
            total += 1
            try:
                mtime = e.stat().st_mtime
            except OSError:
                continue
            if mtime >= cutoff:
                found.append((mtime, e.path))
    found.sort(key=lambda t: t[0], reverse=True)
    return [p for _, p in found], total, len(found)


def aggregate_receipts(state_dir: str, max_files: int = 400, since_days: float = 14) -> dict:
    """Stream the newest receipt files, keep only start and compat lines, aggregate per host version.

    Only the seven RECEIPT_FIELDS ever leave this function: session ids, repo keys and release paths are dropped
    here. A line is counted corrupt only when it carries an ev start/compat marker and still fails to parse; a
    corrupt line without the marker is not detectable without parsing every tool-result line (666 MB on this host).
    """
    paths, total, in_window = _receipt_files(state_dir, since_days)
    chosen = paths[:max_files]
    by_version: dict[str, dict] = {}
    corrupt = other_ev = lines_kept = 0
    for path in chosen:
        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if not any(mk in line for mk in _EV_MARKERS):
                    continue
                if len(line) > _MAX_LINE_PARSE:
                    corrupt += 1
                    continue
                try:
                    obj = json.loads(line)
                except ValueError:
                    corrupt += 1
                    continue
                if not isinstance(obj, dict):
                    corrupt += 1
                    continue
                kept = {k: obj[k] for k in RECEIPT_FIELDS if k in obj}
                ev = kept.get("ev")
                if ev not in ("start", "compat"):
                    other_ev += 1
                    continue
                ver = kept.get("version")
                if not isinstance(ver, str) or not _VER_OK.match(ver):
                    other_ev += 1
                    continue
                lines_kept += 1
                b = by_version.setdefault(ver, _new_version_bucket())
                if ev == "compat":
                    if kept.get("verdict") == "SHADOW":
                        b["compat_shadow"] += 1
                    continue
                b["starts"] += 1
                comp = kept.get("compatible")
                if comp is True:
                    b["compatible_true"] += 1
                elif comp is False:
                    b["compatible_false"] += 1
                else:
                    b["compatible_other"] += 1
                rid = kept.get("releaseId")
                if isinstance(rid, str) and _ID_OK.match(rid):
                    b["release_ids"].add(rid)
                eff = _clean_effective(kept.get("effective"))
                if eff is not None:
                    b["effective_maps"][eff] = b["effective_maps"].get(eff, 0) + 1
                ts = kept.get("ts")
                if isinstance(ts, (int, float)) and not isinstance(ts, bool):
                    b["ts_min"] = ts if b["ts_min"] is None else min(b["ts_min"], ts)
                    b["ts_max"] = ts if b["ts_max"] is None else max(b["ts_max"], ts)
    out_versions = {}
    for ver, b in sorted(by_version.items()):
        out_versions[ver] = {**b, "release_ids": sorted(b["release_ids"]),
                             "effective_maps": [{"effective": json.loads(k), "count": n}
                                                for k, n in sorted(b["effective_maps"].items(), key=lambda kv: -kv[1])]}
    return {"files_total": total, "files_in_window": in_window, "files_scanned": len(chosen),
            "max_files": max_files, "since_days": since_days, "lines_kept": lines_kept,
            "corrupt_lines": corrupt, "other_ev_lines": other_ev, "by_version": out_versions}


def classify_mode(aggregate: dict, host_version: str | None) -> str:
    """SHADOW_OBSERVED | COMPATIBLE_OBSERVED | INCONSISTENT | UNVERIFIED for the host version."""
    b = (aggregate.get("by_version") or {}).get(host_version or "")
    if not b or b.get("starts", 0) < 1:
        return "UNVERIFIED"
    if b["compatible_false"] >= 1 and b["compat_shadow"] >= 1:
        return "SHADOW_OBSERVED"
    if b["compatible_false"] >= 1:
        return "INCONSISTENT"  # starts say incompatible, but the compat receipt that must accompany it is absent
    if b["compatible_true"] >= 1 and b["compat_shadow"] == 0 and b["compatible_other"] == 0:
        return "COMPATIBLE_OBSERVED"
    return "INCONSISTENT"


# ----------------------------------------------------- no-write guard (T-01-08)

def guard_snapshot(claude_dir: str = CLAUDE_DIR) -> dict:
    """sha256 of settings.json, CLAUDE.md and every file under ccr/active. state/ is excluded on purpose:
    live sessions write it continuously, so it cannot be part of a no-write guard."""
    snap: dict[str, str | None] = {}
    for name in ("settings.json", "CLAUDE.md"):
        p = os.path.join(claude_dir, name)
        snap[name] = sha256_file(p) if os.path.isfile(p) else None
    active = os.path.join(claude_dir, "ccr", "active")
    for root, _dirs, files in os.walk(active):
        for f in files:
            full = os.path.join(root, f)
            rel = "ccr/active/" + os.path.relpath(full, active).replace("\\", "/")
            try:
                snap[rel] = sha256_file(full)
            except OSError:
                snap[rel] = None
    return snap


# --------------------------------------------------------------- task 2 rows

def _active_release_id() -> str | None:
    try:
        rid = json.loads(Path(CCR_DIR, "active", "RELEASE.json").read_text(encoding="utf-8-sig")).get("release")
    except (OSError, ValueError, AttributeError):
        return None
    return rid if isinstance(rid, str) and _ID_OK.match(rid) else None


def _mode_row(agg: dict, host_version: str | None, pure: dict | None) -> dict:
    """CCR-MODE: OBSERVED only when live receipts and policy.ts's own verdict agree; never upgraded."""
    cls = classify_mode(agg, host_version)
    b = (agg.get("by_version") or {}).get(host_version or "") or {}
    counts = {k: b.get(k) for k in ("starts", "compatible_true", "compatible_false", "compatible_other", "compat_shadow")}
    data = {"classification": cls, "host_version": host_version, "receipt_counts": counts,
            "release_ids": b.get("release_ids", []), "effective_maps": b.get("effective_maps", []),
            "files_scanned": agg.get("files_scanned"), "since_days": agg.get("since_days"),
            "pure_verdict_row": "CCR-PURE-HOST",
            "pure": {k: (pure or {}).get(k) for k in ("verdict", "compatible", "shadowed", "status")}}
    rid = _active_release_id()
    data["active_release_id"] = rid
    data["active_release_in_receipts"] = (rid in b.get("release_ids", [])) if rid and b else None
    basis = f"{counts['starts']} start receipts ({counts['compatible_false']} compatible=false, {counts['compatible_true']} true), {counts['compat_shadow']} compat SHADOW receipts, {agg.get('files_scanned')} newest files"
    pure_ok = bool(pure) and pure.get("verdict") == "OBSERVED"
    if cls == "SHADOW_OBSERVED":
        if not pure_ok:
            return make_row("CCR-MODE", "UNVERIFIED", f"receipts say SHADOW ({basis}) but policy.ts's own verdict is unavailable, so nothing cross-checks them", {**data, "mode": None})
        if pure.get("compatible") is not False:
            return make_row("CCR-MODE", "UNVERIFIED", f"DISAGREEMENT: receipts say SHADOW ({basis}) but policy.ts says compatible={pure.get('compatible')} for {host_version}; not upgraded", {**data, "mode": None})
        enforcing = sorted({s for m in b.get("effective_maps", []) for s, v in m["effective"].items() if v == "enforce"})
        data["enforcing_surfaces_seen"] = enforcing
        tail = "no surface enforces in any observed start, so this host gets no CCR enforcement today (R9)" if not enforcing else f"surfaces seen enforcing: {enforcing}"
        return make_row("CCR-MODE", "OBSERVED", f"SHADOW on {host_version}: {basis}; policy.ts agrees (compatible false, shadowed {pure.get('shadowed')}); {tail}", {**data, "mode": "SHADOW"})
    if cls == "COMPATIBLE_OBSERVED":
        if not pure_ok:
            return make_row("CCR-MODE", "UNVERIFIED", f"receipts say compatible ({basis}) but policy.ts's own verdict is unavailable", {**data, "mode": None})
        if pure.get("compatible") is not True:
            return make_row("CCR-MODE", "UNVERIFIED", f"DISAGREEMENT: receipts say compatible ({basis}) but policy.ts says compatible={pure.get('compatible')} for {host_version}; not upgraded", {**data, "mode": None})
        maps = b.get("effective_maps", [])
        mode = maps[0]["effective"] if len(maps) == 1 else "PER_EFFECTIVE_MAP"
        return make_row("CCR-MODE", "OBSERVED", f"compatible on {host_version}: {basis}; policy.ts agrees; mode per effective map", {**data, "mode": mode})
    why = {"INCONSISTENT": "start receipts and compat receipts do not line up (incompatible starts with no compat SHADOW receipt, or a mix)",
           "UNVERIFIED": f"no start receipt for host version {host_version} in the scanned window"}[cls]
    return make_row("CCR-MODE", "UNVERIFIED", f"{why}; {basis}", {**data, "mode": None})


def build_task2_rows(version: str | None, active: dict | None) -> list[dict]:
    rows: list[dict] = []
    node_compat = (active or {}).get("compat")
    rid = _active_release_id()
    act = read_compat(ACTIVE_POLICY)
    wt = read_compat(WORKTREE_POLICY)
    rows.append(make_row("CCR-COMPAT-ACTIVE", "OBSERVED" if act is not None else "UNMEASURED",
                         "COMPAT parsed from the active release policy.ts" if act is not None else "COMPAT line absent or malformed",
                         {"compat": act, "policy_path": tokenise(ACTIVE_POLICY), "release_id": rid,
                          "node_agrees": (act == node_compat) if (act is not None and node_compat is not None) else None}))
    rows.append(make_row("CCR-COMPAT-WORKTREE", "OBSERVED" if wt is not None else "UNMEASURED",
                         "COMPAT parsed from the worktree mod policy.ts" if wt is not None else "COMPAT line absent or malformed",
                         {"compat": wt, "policy_path": "mods/cpp-cognitive-runtime/hooks/policy.ts"}))
    if act is not None and wt is not None:
        equal = act == wt
        reason = "active and worktree COMPAT are identical" if equal else (
            f"COMPAT differs; the ACTIVE release governs (the host loads it). only in active: {sorted(set(act) - set(wt))}, only in worktree: {sorted(set(wt) - set(act))}")
        rows.append(make_row("CCR-COMPAT-EQUAL", "OBSERVED", reason, {"equal": equal, "governing": "active"}))
    else:
        rows.append(make_row("CCR-COMPAT-EQUAL", "UNMEASURED", "one of the COMPAT lists could not be parsed", {"equal": None}))

    wt_pure = policy_verdict(WORKTREE_POLICY, version) if version else None
    if wt_pure is None:
        rows.append(make_row("CCR-PURE-HOST-WORKTREE", "UNMEASURED", "no host version to evaluate", {}))
    else:
        rows.append(make_row("CCR-PURE-HOST-WORKTREE", wt_pure["verdict"], wt_pure["reason"],
                             {**wt_pure, "policy_path": "mods/cpp-cognitive-runtime/hooks/policy.ts", "governing": False}))

    state_dir = os.path.join(CCR_DIR, "state")
    ov = read_state_overrides(state_dir)
    off_note = "OFF present: every mode forced off" if ov["off_exists"] else "no OFF file"
    mj = "modes.json " + ("present" if ov["modes_json_present"] else "absent")
    rows.append(make_row("CCR-STATE-OVERRIDES", "OBSERVED", f"{off_note}; {mj}", ov))

    agg = aggregate_receipts(state_dir)
    rows.append(make_row("CCR-RECEIPTS-AGGREGATE", "OBSERVED",
                         f"{agg['files_scanned']} of {agg['files_in_window']} in-window files ({agg['files_total']} total) streamed; {agg['lines_kept']} start/compat lines kept, {agg['corrupt_lines']} corrupt",
                         agg))
    rows.append(_mode_row(agg, version, active))
    return rows


# ------------------------------------------------------------------- report

def build_rows() -> tuple[list[dict], str | None]:
    rows: list[dict] = []
    version = claude_version()
    exe = find_claude()
    if version is None:
        rows.append(make_row("CCR-HOST-VERSION", "UNMEASURED", "claude --version gave no dotted triple", {"version": None}))
    else:
        rows.append(make_row("CCR-HOST-VERSION", "OBSERVED", "claude --version", {"version": version}))

    active = policy_verdict(ACTIVE_POLICY, version) if version else None
    if active is None:
        rows.append(make_row("CCR-PURE-HOST", "UNMEASURED", "no host version to evaluate", {}))
    else:
        rows.append(make_row("CCR-PURE-HOST", active["verdict"], active["reason"],
                             {**active, "governing": True, "why_governing": "the host loads ~/.claude/ccr/active (register.ts stateDir branch)"}))

    compat = (active or {}).get("compat") or []
    if compat:
        member = policy_verdict(ACTIVE_POLICY, compat[0])
        ok = member["verdict"] == "OBSERVED" and member.get("compatible") is True and member.get("shadowed") is False
        rows.append(make_row("CCR-PURE-CONTROL-MEMBER", "OBSERVED" if ok else "CONTRADICTED",
                             "first COMPAT member must be compatible and not shadowed", member))
    else:
        rows.append(make_row("CCR-PURE-CONTROL-MEMBER", "UNMEASURED", "no COMPAT list came back from node", {}))
    empty = policy_verdict(ACTIVE_POLICY, "")
    ok = empty["verdict"] == "OBSERVED" and empty.get("compatible") is False
    rows.append(make_row("CCR-PURE-CONTROL-EMPTY", "OBSERVED" if ok else "CONTRADICTED",
                         "the empty version must be incompatible", empty))
    rows.extend(build_task2_rows(version, active))
    return rows, exe


def write_report(rows: list[dict], path: str, claude_path: str | None = None) -> None:
    report = {
        "schema": SCHEMA,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "claude_path": tokenise(claude_path) if claude_path else None,
        "rows": rows,
    }
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True, help="where to write the JSON report")
    args = ap.parse_args(argv)
    rows, exe = build_rows()
    write_report(rows, args.out, exe)
    for r in rows:
        print(f"{r['verdict']:12} {r['id']}: {r['reason']}")
    blocked = [r["id"] for r in rows if r["verdict"] in ("BLOCKED", "UNMEASURED", "CONTRADICTED")]
    return 1 if blocked else 0


if __name__ == "__main__":
    sys.exit(main())
