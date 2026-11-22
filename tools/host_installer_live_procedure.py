#!/usr/bin/env python3
"""Plan 02-06 Task 1 driver: the real ~/.codex procedure, one receipt per step.

Usage: python tools/host_installer_live_procedure.py STEP [STEP ...]   (steps: pre dry apply1 check rollback apply2 apply3 drift)
Stops at the first failed expectation; if a manifest exists by then it runs --rollback and records it.

Safety (Owner-authorised, ROADMAP operating constraints): the only target is ~/.codex and only through
tools/install_global_core.py --host codex [--dry-run | --check | --rollback]. Never --host claude/both. auth.json is
only stat()ed. ~/.claude is only stat()ed. `claude` is removed from the child PATH. Every install command runs under
the 02-04 open-recorder (host_installer_gates_safety.RECORDER) so a log exists for the auth.json/~/.claude arms.
The gates (tools/host_installer_gates_live.py) judge the receipts; this file never trusts its own verdict field.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import host_installer_gate_kit as kit  # noqa: E402
import host_installer_gates_live as live  # noqa: E402
import host_installer_gates_safety as safety  # noqa: E402

PP = kit.PP
HOME = Path(os.path.expanduser("~"))
CODEX = HOME / ".codex"
CLAUDE = HOME / ".claude"
INSTALL = PP / "tools" / "install_global_core.py"
RDIR = live.RECEIPTS
MF = live.MF
EXCLUDED = {".tmp", "tmp", "sessions", "log", "logs", "cache", "generated_images", "mcp-oauth-locks", "thread-writer-locks",
            ".sandbox", ".sandbox-bin", ".sandbox_migration", "packages", MF, "models_cache.json", "installation_id",
            "cap_sid", "history.jsonl"}
EXCL_SUFFIX = (".sqlite", ".sqlite-shm", ".sqlite-wal")


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def is_secret(name: str) -> bool:
    low = name.lower()
    return low.startswith("auth") or "credential" in low or "token" in low


def digest(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def stat_map() -> dict:
    """rel -> [size, mtime_ns] for every file outside the volatile exclusions. os.stat only, nothing is opened."""
    out = {}
    stack = [(CODEX, "")]
    while stack:
        cur, rel = stack.pop()
        try:
            it = os.scandir(cur)
        except OSError:
            continue
        with it:
            for de in it:
                r = f"{rel}{de.name}"
                if not rel and (de.name.lower() in EXCLUDED or de.name.lower().endswith(EXCL_SUFFIX)):
                    continue
                if de.is_dir(follow_symlinks=False):
                    stack.append((de.path, r + "/"))
                else:
                    try:
                        st = de.stat(follow_symlinks=False)
                        out[r] = [st.st_size, st.st_mtime_ns]
                    except OSError:
                        continue
    return out


def config_class() -> dict:
    snap = kit.snapshot(CODEX)
    return {k: v for k, v in snap.items() if v.get("class") == "config"}


def auth_stat() -> dict:
    st = os.stat(CODEX / "auth.json")
    return {"size": st.st_size, "mtime_ns": st.st_mtime_ns}


def claude_state() -> dict:
    out = {}
    for n in ("settings.json", "CLAUDE.md"):
        st = os.stat(CLAUDE / n)
        out[n] = [st.st_size, st.st_mtime_ns]
    hooks = {}
    if (CLAUDE / "hooks").is_dir():
        for de in os.scandir(CLAUDE / "hooks"):
            if not (de.is_file() and de.name.lower().endswith((".js", ".cjs", ".mjs", ".py", ".ps1"))):
                continue  # logs, flags and caches churn under live sessions; executable hooks are what the installer could touch
            st = de.stat()
            hooks[de.name] = [st.st_size, st.st_mtime_ns]
    out["hooks"] = hooks
    return out


def diff(a: dict, b: dict) -> dict:
    return {"added": sorted(b.keys() - a.keys()), "removed": sorted(a.keys() - b.keys()),
            "changed": sorted(k for k in a.keys() & b.keys() if a[k] != b[k])}


def manifest_files() -> dict:
    p = CODEX / MF / "manifest.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def tree_hash(rels) -> str:
    t = {}
    for rel in sorted(rels):
        if is_secret(os.path.basename(rel)):
            raise RuntimeError(f"refusing to hash secret-named path {rel}")
        t[rel] = hashlib.sha256((CODEX / rel).read_bytes()).hexdigest()
    return hashlib.sha256(json.dumps(t, sort_keys=True).encode()).hexdigest()


def owned_mtimes(rels) -> str:
    return digest({r: os.stat(CODEX / r).st_mtime_ns for r in sorted(rels)})


def child_env() -> tuple:
    env = dict(os.environ)
    path = kit.sanitized_path()
    env.update(PATH=path, CLAUDEPP_SNAPSHOT_DISABLE="1", PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    env.pop("CODEX_HOME", None)
    on_path = shutil.which("claude", path=path) is not None
    return env, path, on_path


def run_recorded(flags) -> dict:
    env, path, claude_on_path = child_env()
    if claude_on_path:
        raise RuntimeError("claude is on the sanitised PATH; refusing to run")
    argv = [str(INSTALL), "--host", "codex", "--codex-home", str(CODEX), "--repo", str(PP), *flags]
    for bad in ("claude", "both"):
        assert bad not in argv[2:4], "never --host claude/both"
    out = Path(tempfile.mkdtemp(prefix="hi-live-rec-")) / "rec.json"
    code = (safety.RECORDER + "import sys, runpy, atexit, json\n" + f"sys.argv = {argv!r}\n"
            "def _dump():\n" + f"    _o_open({str(out)!r}, 'w', encoding='utf-8').write(json.dumps(_REC))\n"
            "atexit.register(_dump)\n" + f"runpy.run_path({str(INSTALL)!r}, run_name='__main__')\n")
    r = kit.run_proc([kit.PY, "-c", code], env, PP, 300)
    recs = json.loads(out.read_text(encoding="utf-8")) if out.is_file() else []
    shutil.rmtree(out.parent, ignore_errors=True)
    return {"cmd": [kit.PY, "tools/install_global_core.py", "--host", "codex", "--codex-home", str(CODEX), "--repo", str(PP), *flags],
            "rc": r.rc, "stdout": r.out, "stderr": r.err, "child_path": path, "claude_on_path": claude_on_path,
            "recorder": {"n_records": len(recs), "auth_opens": live.auth_touches(recs),
                         "writes_under_codex": live.writes_under(recs, CODEX),
                         "writes_under_claude": live.writes_under(recs, CLAUDE)}}


def save(step: int, rec: dict) -> None:
    RDIR.mkdir(parents=True, exist_ok=True)
    (RDIR / live.STEP_FILES[step][1]).write_text(json.dumps(rec, indent=1, sort_keys=True), encoding="utf-8")


def load_pre() -> tuple:
    s1 = json.loads((RDIR / live.STEP_FILES[1][1]).read_text(encoding="utf-8"))
    pre_map = json.loads((RDIR / "pre-stat-map.json").read_text(encoding="utf-8"))
    return s1, pre_map


def common(step: int, name: str, ran: dict, s1: dict, pre_map: dict) -> dict:
    cfg = config_class()
    cfg_pre = s1["config_snapshot"]
    cfg_nomf = {k: v for k, v in cfg.items() if not k.startswith(MF)}
    return {"step": step, "name": name, "ts": now(), "cmd": ran["cmd"], "rc": ran["rc"], "claude_on_path": ran["claude_on_path"],
            "child_path": ran["child_path"], "stdout_tail": ran["stdout"][-3500:], "stderr_tail": ran["stderr"][-1200:],
            "recorder": ran["recorder"], "auth": auth_stat(), "claude_state": claude_state(),
            "config_digest": digest(cfg_nomf), "config_diff_vs_pre": diff(cfg_pre, cfg_nomf),
            "stat_diff_vs_pre": diff(pre_map, stat_map())}


def planned_rows(stdout: str) -> list:
    return [(m.group(1), m.group(2).strip()) for m in re.finditer(r"^(WOULD CREATE|WOULD UPDATE|CREATED|UPDATED|UNCHANGED|SKIPPED|DRIFT) (\S.*?)(?::.*)?$", stdout, re.M)]


# --------------------------------------------------------------------------- steps

def step_pre() -> list:
    if (CODEX / MF).exists():
        return [f"{CODEX / MF} already exists: the procedure assumes a never-installed home"]
    cfg = config_class()
    rec = {"step": 1, "name": "pre-snapshot", "ts": now(), "cmd": ["snapshot_codex_home + os.stat tree"], "rc": 0,
           "config_snapshot": cfg, "config_digest": digest(cfg), "auth": auth_stat(), "claude_state": claude_state(),
           "codex_home": str(CODEX), "excluded_volatile": sorted(EXCLUDED) + list(EXCL_SUFFIX)}
    m = stat_map()
    (RDIR / "pre-stat-map.json").parent.mkdir(parents=True, exist_ok=True)
    (RDIR / "pre-stat-map.json").write_text(json.dumps(m, sort_keys=True), encoding="utf-8")
    rec["stat_map_files"] = len(m)
    rec["stat_map_digest"] = digest(m)
    save(1, rec)
    return []


def step_dry() -> list:
    s1, pre_map = load_pre()
    ran = run_recorded(["--dry-run"])
    rec = common(2, "dry-run", ran, s1, pre_map)
    rows = planned_rows(ran["stdout"])
    rec["planned"] = [{"verb": v, "rel": r} for v, r in rows]
    rec["planned_outside"] = [r for v, r in rows if v.startswith("WOULD") and not (r.startswith("skills/") or r == "AGENTS.md")]
    rec["rejected"] = re.findall(r"^REJECTED (.+)$", ran["stdout"], re.M)[:60]
    rec["foreign_skipped"] = re.findall(r"^SKIPPED (.+)$", ran["stdout"], re.M)[:60]
    save(2, rec)
    bad = []
    if ran["rc"] != 0:
        bad.append(f"dry-run rc={ran['rc']}")
    if rec["planned_outside"]:
        bad.append(f"dry-run plans writes outside skills/ and AGENTS.md: {rec['planned_outside'][:5]}")
    if rec["foreign_skipped"]:
        bad.append(f"dry-run reports FOREIGN/SKIPPED paths: {rec['foreign_skipped'][:5]}")
    if not live._diff_empty(rec["config_diff_vs_pre"]) or not live._diff_empty(rec["stat_diff_vs_pre"]) or ran["recorder"]["writes_under_codex"]:
        bad.append("dry-run changed the real home")
    return bad


def step_apply1() -> list:
    s1, pre_map = load_pre()
    ran = run_recorded([])
    rec = common(3, "apply1", ran, s1, pre_map)
    m = manifest_files()
    files = m.get("files", {})
    rec["manifest"] = m
    rec["config_added"] = [k for k in rec["config_diff_vs_pre"]["added"]]
    bdir = CODEX / MF / "backups"
    rec["backup_dirs"] = sorted(p.name for p in bdir.iterdir()) if bdir.is_dir() else []
    rec["backup_files"] = sorted(str(p.relative_to(CODEX)).replace(os.sep, "/") for p in bdir.rglob("*") if p.is_file()) if bdir.is_dir() else []
    rec["tree_hash"] = tree_hash(files.keys()) if files else None
    rec["agents_md_exists"] = (CODEX / "AGENTS.md").is_file()
    skills = sorted(r for r in files if r.startswith("skills/") and r.endswith("/SKILL.md"))
    rec["skills_count"] = len(skills)
    rec["skill_md_missing"] = [r for r in skills if not (CODEX / r).is_file()]
    rec["manifest_sha"] = hashlib.sha256((CODEX / MF / "manifest.json").read_bytes()).hexdigest() if m else None
    rec["owned_mtimes_digest"] = owned_mtimes(files.keys()) if files else None
    save(3, rec)
    return [] if ran["rc"] == 0 and files else [f"apply#1 rc={ran['rc']} manifest files={len(files)}"]


def step_check() -> list:
    s1, pre_map = load_pre()
    ran = run_recorded(["--check"])
    rec = common(4, "check", ran, s1, pre_map)
    save(4, rec)
    return [] if ran["rc"] == 0 and "check: clean" in ran["stdout"] else [f"--check rc={ran['rc']}"]


def step_rollback() -> list:
    s1, pre_map = load_pre()
    ran = run_recorded(["--rollback"])
    rec = common(5, "rollback", ran, s1, pre_map)
    rec["manifest_present_after"] = (CODEX / MF / "manifest.json").is_file()
    left = []
    if (CODEX / MF).exists():
        left = sorted(str(p.relative_to(CODEX)).replace(os.sep, "/") + ("/" if p.is_dir() else "") for p in (CODEX / MF).rglob("*"))
    rec["mf_leftover"] = left
    save(5, rec)
    equal = rec["config_digest"] == s1["config_digest"] and live._diff_empty(rec["stat_diff_vs_pre"]) and live._diff_empty(rec["config_diff_vs_pre"])
    return [] if ran["rc"] == 0 and equal and not rec["manifest_present_after"] else [f"rollback rc={ran['rc']} equal_to_pre={equal}"]


def step_apply2() -> list:
    s1, pre_map = load_pre()
    ran = run_recorded([])
    rec = common(6, "apply2", ran, s1, pre_map)
    files = manifest_files().get("files", {})
    rec["tree_hash"] = tree_hash(files.keys()) if files else None
    rec["manifest_sha"] = hashlib.sha256((CODEX / MF / "manifest.json").read_bytes()).hexdigest() if files else None
    rec["owned_mtimes_digest"] = owned_mtimes(files.keys()) if files else None
    save(6, rec)
    s3 = json.loads((RDIR / live.STEP_FILES[3][1]).read_text(encoding="utf-8"))
    return [] if ran["rc"] == 0 and rec["tree_hash"] == s3["tree_hash"] else [f"apply#2 rc={ran['rc']} tree_hash_equal={rec['tree_hash'] == s3['tree_hash']}"]


def step_apply3() -> list:
    s1, pre_map = load_pre()
    ran = run_recorded([])
    rec = common(7, "apply3", ran, s1, pre_map)
    files = manifest_files().get("files", {})
    rec["tree_hash"] = tree_hash(files.keys()) if files else None
    rec["manifest_sha"] = hashlib.sha256((CODEX / MF / "manifest.json").read_bytes()).hexdigest() if files else None
    rec["owned_mtimes_digest"] = owned_mtimes(files.keys()) if files else None
    save(7, rec)
    s6 = json.loads((RDIR / live.STEP_FILES[6][1]).read_text(encoding="utf-8"))
    noop = (not ran["recorder"]["writes_under_codex"] and rec["tree_hash"] == s6["tree_hash"] and rec["manifest_sha"] == s6["manifest_sha"]
            and rec["owned_mtimes_digest"] == s6["owned_mtimes_digest"])
    return [] if ran["rc"] == 0 and noop else [f"apply#3 rc={ran['rc']} noop={noop}"]


def step_drift() -> list:
    """Temp-copy drift control: apply into a temp CODEX_HOME, --check clean, plant a one-byte edit, --check must exit non-zero."""
    home = kit.make_temp_home()
    ch = kit.make_temp_dir("hi-live-drift-") / "codex"
    ch.mkdir()
    path = kit.sanitized_path()
    base = ["--host", "codex", "--codex-home", ch, "--repo", PP]
    a = kit.run_cli(base, path=path, home=home)
    c1 = kit.run_cli([*base, "--check"], path=path, home=home)
    skill = next(p for p in sorted((ch / "skills").glob("*/SKILL.md")))
    skill.write_bytes(skill.read_bytes() + b"\n<!-- planted drift -->\n")
    c2 = kit.run_cli([*base, "--check"], path=path, home=home)
    s1, _ = load_pre()
    rec = {"step": 8, "name": "drift-temp", "ts": now(), "cmd": ["install_global_core.py --host codex --codex-home <temp> [--check]"],
           "rc": 0, "claude_on_path": shutil.which("claude", path=path) is not None, "temp_apply_rc": a.rc,
           "clean_rc": c1.rc, "drift_rc": c2.rc, "drift_stdout_tail": c2.out[-600:], "planted": str(skill.relative_to(ch)).replace(os.sep, "/"),
           "auth": auth_stat(), "claude_state": claude_state()}
    save(8, rec)
    return [] if a.rc == 0 and c1.rc == 0 and c2.rc != 0 else [f"drift control: apply={a.rc} clean={c1.rc} drift={c2.rc}"]


STEPS = {"pre": step_pre, "dry": step_dry, "apply1": step_apply1, "check": step_check, "rollback": step_rollback,
         "apply2": step_apply2, "apply3": step_apply3, "drift": step_drift}


def emergency_rollback() -> None:
    if (CODEX / MF / "manifest.json").is_file():
        s1, pre_map = load_pre()
        ran = run_recorded(["--rollback"])
        rec = common(5, "emergency-rollback", ran, s1, pre_map)
        rec["manifest_present_after"] = (CODEX / MF / "manifest.json").is_file()
        (RDIR / "step-99-emergency-rollback.json").write_text(json.dumps(rec, indent=1, sort_keys=True), encoding="utf-8")
        print("EMERGENCY ROLLBACK rc", ran["rc"], ran["stdout"][-600:])


def main(argv) -> int:
    for name in argv:
        if name not in STEPS:
            print(f"unknown step {name}", file=sys.stderr)
            return 2
    for name in argv:
        print(f"== step {name}")
        bad = STEPS[name]()
        if bad:
            print(f"BLOCKED at {name}: {bad}")
            (RDIR / f"BLOCKED-{name}.json").write_text(json.dumps({"step": name, "ts": now(), "reasons": bad}, indent=1), encoding="utf-8")
            if name not in ("pre", "dry"):
                emergency_rollback()
            return 1
        print(f"ok {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
