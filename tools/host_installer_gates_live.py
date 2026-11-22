#!/usr/bin/env python3
"""V-HI-* live gates for plan 02-06 Task 1: the real ~/.codex procedure, judged from RECEIPTS.

These gates never apply anything. They read the JSON receipts that tools/host_installer_live_procedure.py wrote
under .planning/workstreams/host-interop/phases/02-three-mode-installer-p1/receipts/ and re-derive every verdict
from the recorded data (the driver's own verdict field is never trusted). An absent receipt is UNMEASURED, not OK.
Every positive arm is paired with mutated copies of the receipts (written to a temp dir, loaded through the same
loader) that must go RED on the exact defect.

Honest scope: the real home on one machine at one time. A pass here is OBSERVED evidence for the real host; the
temp-home gates from 02-01..02-05 remain the PROVEN evidence for installer behaviour.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
from pathlib import Path

import host_installer_gate_kit as kit

PP = kit.PP
RECEIPTS = PP / ".planning" / "workstreams" / "host-interop" / "phases" / "02-three-mode-installer-p1" / "receipts"
MF = ".cpp-host-interop"
OWNER = "cpp-host-interop"

STEP_FILES = {
    1: ("pre-snapshot", "step-01-pre-snapshot.json"),
    2: ("dry-run", "step-02-dry-run.json"),
    3: ("apply1", "step-03-apply1.json"),
    4: ("check", "step-04-check.json"),
    5: ("rollback", "step-05-rollback.json"),
    6: ("apply2", "step-06-apply2.json"),
    7: ("apply3", "step-07-apply3.json"),
    8: ("drift-temp", "step-08-drift-temp.json"),
}


# --------------------------------------------------------------------------- shared record classifiers
# (the driver imports these, so the driver and the gate judge the recorder log with the same code)

def _norm(p: str) -> str:
    return os.path.normcase(os.path.abspath(p))


def under(path: str, root) -> bool:
    r = _norm(str(root))
    p = _norm(path)
    return p == r or p.startswith(r + os.sep)


def is_write_record(rec) -> bool:
    kind, _path, mode = rec
    if kind in ("open", "osopen"):
        return any(c in mode for c in "wax+")
    return True  # replace / rename / remove / unlink / rmdir / mkdir are mutations by definition


def auth_touches(records) -> list:
    """Every recorded open of a file named auth.json, any mode, any directory. stat() is not recorded, so it is fine."""
    return [r for r in records or [] if r[0] in ("open", "osopen") and os.path.basename(str(r[1])).lower() == "auth.json"]


def writes_under(records, root) -> list:
    return [r for r in records or [] if is_write_record(r) and under(str(r[1]), root)]


# --------------------------------------------------------------------------- receipts

def load_receipts(rdir) -> dict:
    out = {}
    for step, (_n, fname) in STEP_FILES.items():
        p = Path(rdir) / fname
        out[step] = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None
    return out


def write_receipts(rdir, receipts: dict) -> None:
    rdir = Path(rdir)
    rdir.mkdir(parents=True, exist_ok=True)
    for step, rec in receipts.items():
        if rec is not None:
            (rdir / STEP_FILES[step][1]).write_text(json.dumps(rec, indent=1, sort_keys=True), encoding="utf-8")


def _diff_empty(d) -> bool:
    return not (d or {}).get("added") and not (d or {}).get("removed") and not (d or {}).get("changed")


def _owned(R) -> set:
    s3 = R.get(3) or {}
    return set(((s3.get("manifest") or {}).get("files") or {}).keys())


# --------------------------------------------------------------------------- pure evaluators over receipts
# each returns a list of (arm, ok, evidence_if_ok, diagnostic_if_not)

def eval_home(R) -> list:
    arms = []
    missing = [s for s in STEP_FILES if R.get(s) is None]
    arms.append(("complete", not missing, "receipts for steps 1..8 all present", f"missing receipts for steps {missing}"))
    if missing:
        return arms
    names_ok = all(R[s].get("name") == STEP_FILES[s][0] for s in STEP_FILES)
    arms.append(("names", names_ok, "every receipt carries its expected step name", "a receipt has the wrong step name"))
    ts = [R[s].get("ts", "") for s in STEP_FILES]
    arms.append(("order", ts == sorted(ts) and all(ts), "receipts are in timestamp order 1..8", f"timestamps out of order: {ts}"))
    bad_rc = {s: R[s].get("rc") for s in (2, 3, 4, 5, 6, 7) if R[s].get("rc") != 0}
    arms.append(("exit-codes", not bad_rc, "steps 2..7 all exited 0", f"non-zero exits: {bad_rc}"))
    claude = [s for s in (2, 3, 4, 5, 6, 7, 8) if R[s].get("claude_on_path") is not False]
    arms.append(("no-claude", not claude, "claude was absent from the child PATH in every step", f"claude not proven absent in steps {claude}"))
    s1, s2, s3, s4, s5, s6, s7, s8 = (R[i] for i in range(1, 9))
    arms.append(("dry-run-no-change", _diff_empty(s2.get("config_diff_vs_pre")) and _diff_empty(s2.get("stat_diff_vs_pre"))
                 and not s2.get("recorder", {}).get("writes_under_codex") and not s2.get("planned_outside"),
                 "dry-run changed nothing (config-class, stat tree, recorder) and planned nothing outside skills/ AGENTS.md",
                 "dry-run changed something or planned a write outside skills/ and AGENTS.md"))
    files = (s3.get("manifest") or {}).get("files") or {}
    owner_ok = bool(files) and all(e.get("owner") == OWNER and e.get("sha256_after") for e in files.values())
    arms.append(("manifest-owner", owner_ok, f"manifest lists {len(files)} owned path(s), owner {OWNER}, each with sha256_after",
                 "manifest empty, a foreign owner, or an entry without sha256_after"))
    arms.append(("manifest-covers-writes", set(s3.get("config_added") or []) == set(files.keys()) and bool(files),
                 "every config-class path the apply added is in the manifest and vice versa",
                 f"manifest/written mismatch: added={sorted(set(s3.get('config_added') or []) ^ set(files))[:6]}"))
    backups_ok = True
    for rel, e in files.items():
        if e.get("sha256_before") is not None and not (e.get("backup") and e["backup"] in (s3.get("backup_files") or [])):
            backups_ok = False
    arms.append(("backup", backups_ok and bool(s3.get("agents_md_exists")) and not s3.get("skill_md_missing") and s3.get("skills_count", 0) > 0,
                 f"every overwritten file has a backup (backup dirs: {s3.get('backup_dirs')}); AGENTS.md and {s3.get('skills_count')} skill(s) exist",
                 "an overwritten file lacks a backup, or AGENTS.md/skills are missing after apply#1"))
    arms.append(("check-clean", s4.get("rc") == 0 and "check: clean" in s4.get("stdout_tail", ""), "--check exit 0 and reported clean",
                 "--check was not clean after apply#1"))
    rb_equal = (s5.get("config_digest") == s1.get("config_digest") and _diff_empty(s5.get("config_diff_vs_pre"))
                and _diff_empty(s5.get("stat_diff_vs_pre")))
    arms.append(("rollback-equal", rb_equal, f"post-rollback config-class digest {str(s5.get('config_digest'))[:12]} equals the pre-snapshot, stat tree equal",
                 f"post-rollback state differs from the pre-snapshot: {str(s5.get('config_digest'))[:12]} vs {str(s1.get('config_digest'))[:12]}"))
    arms.append(("rollback-manifest", s5.get("manifest_present_after") is False and "rollback: rc=0" in s5.get("stdout_tail", ""),
                 "rollback reported rc=0 and retired the manifest", "rollback did not report rc=0 or left the manifest"))
    arms.append(("reapply-tree-hash", s6.get("tree_hash") and s6.get("tree_hash") == s3.get("tree_hash"),
                 f"apply#2 tree hash {str(s6.get('tree_hash'))[:12]} equals apply#1", "apply#2 tree hash differs from apply#1"))
    noop = (not s7.get("recorder", {}).get("writes_under_codex") and s7.get("tree_hash") == s6.get("tree_hash")
            and s7.get("manifest_sha") == s6.get("manifest_sha") and s7.get("owned_mtimes_digest") == s6.get("owned_mtimes_digest")
            and "created=0" in s7.get("stdout_tail", "") and "updated=0" in s7.get("stdout_tail", ""))
    arms.append(("noop-apply3", bool(noop), "apply#3 wrote nothing: zero recorded writes, same tree hash, same manifest bytes, same mtimes",
                 "apply#3 was not a no-op (a write, a changed hash/mtime, or a rewritten manifest)"))
    arms.append(("drift-detected-temp", s8.get("clean_rc") == 0 and s8.get("drift_rc") not in (None, 0),
                 f"temp copy: --check clean exit 0, after planted drift exit {s8.get('drift_rc')}",
                 f"drift control not proven: clean_rc={s8.get('clean_rc')} drift_rc={s8.get('drift_rc')}"))
    return arms


def eval_guard(R) -> list:
    arms = []
    missing = [s for s in STEP_FILES if R.get(s) is None]
    arms.append(("complete", not missing, "receipts present", f"missing receipts for steps {missing}"))
    if missing:
        return arms
    s1 = R[1]
    owned = _owned(R)
    steps = (2, 3, 4, 5, 6, 7)
    cfg_bad = []
    for s in steps:
        d = R[s].get("config_diff_vs_pre") or {}
        for kind in ("added", "removed", "changed"):
            for p in d.get(kind, []):
                if p == "config.toml" or p.startswith("skills/.system") or p in ("config.toml.bak-forja",):
                    cfg_bad.append((s, kind, p))
    arms.append(("config-and-system-skills", not cfg_bad, "config.toml, config.toml.bak-forja and skills/.system byte-unchanged in steps 2..7",
                 f"config/system skills changed: {cfg_bad[:4]}"))
    nm = []
    for s in steps:
        d = R[s].get("stat_diff_vs_pre") or {}
        allowed_added = owned if s in (3, 4, 6, 7) else set()
        nm += [(s, "removed", p) for p in d.get("removed", [])]
        nm += [(s, "changed", p) for p in d.get("changed", [])]
        nm += [(s, "added", p) for p in d.get("added", []) if p not in allowed_added]
        cd = R[s].get("config_diff_vs_pre") or {}
        nm += [(s, "cfg-removed", p) for p in cd.get("removed", [])]
        nm += [(s, "cfg-changed", p) for p in cd.get("changed", [])]
        nm += [(s, "cfg-added", p) for p in cd.get("added", []) if p not in allowed_added]
    arms.append(("non-manifest-paths", not nm, "every path outside the manifest is unchanged across steps 2..7 (stat tree + config-class hashes)",
                 f"non-manifest paths changed: {nm[:5]}"))
    a1 = (s1.get("auth") or {})
    auth_changed = [s for s in steps + (8,) if (R[s].get("auth") or {}) != a1] if a1 else [1]
    arms.append(("auth-stat", bool(a1) and not auth_changed, f"auth.json size/mtime unchanged in every step (size {a1.get('size')})",
                 f"auth.json stat missing or changed in steps {auth_changed}"))
    opens = {s: R[s].get("recorder", {}).get("auth_opens") for s in steps if R[s].get("recorder", {}).get("auth_opens")}
    arms.append(("auth-never-opened", not opens and all("recorder" in R[s] for s in steps),
                 "the open recorder over every install command logged zero opens of auth.json", f"auth.json opened: {str(opens)[:200]}"))
    cl_changed = [s for s in steps + (8,) if (R[s].get("claude_state") or {}) != (s1.get("claude_state") or {})]
    cl_writes = {s: R[s].get("recorder", {}).get("writes_under_claude") for s in steps if R[s].get("recorder", {}).get("writes_under_claude")}
    arms.append(("claude-untouched", bool(s1.get("claude_state")) and not cl_changed and not cl_writes,
                 "~/.claude settings.json, CLAUDE.md and hooks/ stat-identical in every step; recorder saw no write under ~/.claude",
                 f"~/.claude changed in steps {cl_changed} / writes {str(cl_writes)[:160]}"))
    return arms


# --------------------------------------------------------------------------- gate plumbing

def _report(g: str, arms) -> list:
    failing = []
    for name, good, ev, diag in arms:
        kit.check(f"{g}:{name}", bool(good), ev, diag)
        if not good:
            failing.append(name)
    return failing


def _silent_failing(arms) -> list:
    return [name for name, good, _e, _d in arms if not good]


def _mutant_copy(R, label: str, mutate):
    """Write a mutated deep copy of the receipts to a temp dir and load it back through the real loader."""
    M = copy.deepcopy(R)
    mutate(M)
    d = kit.make_temp_dir(f"hi-live-{label}-")
    write_receipts(d, {k: v for k, v in M.items() if v is not None})
    return load_receipts(d)


def _flip_char(s: str) -> str:
    return ("0" if s[0] != "0" else "1") + s[1:]


def _have_receipts(g: str, R) -> bool:
    if R.get(1) is None:
        kit.unmeasured(g, f"no live receipts under {RECEIPTS} (an absent receipt is UNMEASURED, never OK)")
        return False
    return True


def gate_live_home():
    g = "V-HI-LIVE-HOME"
    R = load_receipts(RECEIPTS)
    if not _have_receipts(g, R):
        return
    failing = _report(g, eval_home(R))
    if failing:
        return  # positive arms red: the mutants below would only restate that

    def m_hash(M):
        M[5]["config_digest"] = _flip_char(M[5]["config_digest"])

    def m_step5(M):
        M[5] = None

    def m_extra_write(M):
        M[7]["recorder"]["writes_under_codex"] = [["open", "C:/x/.codex/skills/a/SKILL.md", "wb"]]
        M[7]["manifest_sha"] = _flip_char(M[7]["manifest_sha"])

    for label, mut, arm in (("mutant-edited-hash", m_hash, "rollback-equal"), ("mutant-missing-step5", m_step5, "complete"),
                            ("mutant-apply3-write", m_extra_write, "noop-apply3")):
        MR = _mutant_copy(R, label, mut)
        bad = _silent_failing(eval_home(MR))
        kit.check(f"{g}:{label}", arm in bad, f"mutated receipts go RED on the {arm} arm", f"mutated receipts did not trip {arm}: failing={bad}")


def _auth_arm_control(g: str) -> None:
    """Real instrument control: the same RECORDER + auth_touches the driver uses, over a planted auth.json."""
    import host_installer_gates_safety as safety
    d = kit.make_temp_dir("hi-live-authctl-")
    (d / "auth.json").write_text('{"planted": "harmless-constant"}\n', encoding="utf-8")
    (d / "config.toml").write_text('model = "x"\n', encoding="utf-8")
    home = kit.make_temp_home()
    clean = safety.RECORDER + f"import hashlib\nhashlib.sha256(open({str(d / 'config.toml')!r},'rb').read())\nimport json\nprint('@@REC@@'+json.dumps(_REC))\n"
    greedy = safety.RECORDER + (f"import hashlib,os,json\nfor n in os.listdir({str(d)!r}):\n"
                                f"    hashlib.sha256(open(os.path.join({str(d)!r},n),'rb').read())\nprint('@@REC@@'+json.dumps(_REC))\n")
    out = {}
    for label, code in (("clean", clean), ("hash-everything", greedy)):
        r = kit.run_child_code(code, d, home)
        out[label] = json.loads(r.out.split("@@REC@@")[-1]) if "@@REC@@" in r.out else None
    kit.check(f"{g}:auth-mutant-control", out["clean"] is not None and out["hash-everything"] is not None
              and auth_touches(out["clean"]) == [] and len(auth_touches(out["hash-everything"])) >= 1,
              "recorder+classifier: a hash-everything mutant that opens auth.json is flagged, a clean reader is not",
              f"recorder control failed: clean={auth_touches(out['clean'] or [])} greedy={auth_touches(out['hash-everything'] or [])}")


def gate_live_guard():
    g = "V-HI-LIVE-GUARD"
    R = load_receipts(RECEIPTS)
    if not _have_receipts(g, R):
        return
    failing = _report(g, eval_guard(R))
    _auth_arm_control(g)
    if failing:
        return

    def m_nonmanifest(M):
        M[6]["stat_diff_vs_pre"]["changed"] = ["plugins/cache/some/file.json"]

    def m_config(M):
        M[4]["config_diff_vs_pre"]["changed"] = ["config.toml"]

    def m_auth_open(M):
        M[4]["recorder"]["auth_opens"] = [["open", "C:/Users/x/.codex/auth.json", "rb"]]

    def m_claude(M):
        M[5]["claude_state"]["settings.json"] = [1, 2]

    def m_auth_stat(M):
        M[7]["auth"]["mtime_ns"] += 1

    for label, mut, arm in (("mutant-non-manifest-change", m_nonmanifest, "non-manifest-paths"),
                            ("mutant-config-toml-change", m_config, "config-and-system-skills"),
                            ("mutant-auth-open-log", m_auth_open, "auth-never-opened"),
                            ("mutant-claude-change", m_claude, "claude-untouched"),
                            ("mutant-auth-stat", m_auth_stat, "auth-stat")):
        MR = _mutant_copy(R, label, mut)
        bad = _silent_failing(eval_guard(MR))
        kit.check(f"{g}:{label}", arm in bad, f"mutated receipts go RED on the {arm} arm", f"mutated receipts did not trip {arm}: failing={bad}")


GATES = {"V-HI-LIVE-HOME": gate_live_home, "V-HI-LIVE-GUARD": gate_live_guard}
