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
import re
import shutil
import sys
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


# --------------------------------------------------------------------------- V-HI-LIVE-RUNS (plan 02-06 Task 2)
# Read-only over the mission ledger, the two driver receipts, the saved stdout and the saved rollouts. It never starts
# codex and never calls run_real. Honest scope: two counted runs on one host; the strongest verdict a single run can earn
# is OBSERVED. PROVEN is not in the allowed vocabulary for these receipts.

LEDGER_REAL = PP / ".planning" / "workstreams" / "host-interop" / "codex-run-ledger.jsonl"
RUN_VERDICTS = ("BLOCKED", "OBSERVED")  # closed vocabulary for phase-02 live runs; PROVEN and PENDING-GATE are RED
RUN_PURPOSE = {"A": "P2 run A skill use", "B": "P2 run B AGENTS.md"}
TOKEN_LINE = re.compile(r"^<!-- cpp-agents-sha (global|repo): ([0-9a-f]{12}) -->$")
TOOL_PAYLOAD_OK = {"message", "reasoning"}
TOOL_EVENT = re.compile(r"exec|command|tool|patch|shell", re.I)


def _agents_md():
    if str(PP) not in sys.path:
        sys.path.insert(0, str(PP))
    from modules.host_interop import agents_md
    return agents_md


def _run_cap():
    if str(PP) not in sys.path:
        sys.path.insert(0, str(PP))
    from modules.host_interop import run_cap
    return run_cap


def expected_tokens() -> dict:
    """Recompute the installer tokens from the files, exactly as agents_md does: sha256[:12] of the body (header excluded).
    global = the kernel digest the installer projects; repo = the compiled body of the committed repo AGENTS.md."""
    am = _agents_md()
    glob = am.sha12(am._read_lf(PP / am.KERNEL_REL))
    data = am._read_lf(PP / am.AGENTS_REL)
    hdr = am.header("repo", "0" * 12).encode("utf-8")
    body = data[len(hdr):]
    return {"global": glob, "repo": am.sha12(body), "repo_header_token": (re.search(rb"cpp-agents-sha repo: ([0-9a-f]{12})", data) or [None, b""])[1].decode()}


def _read_jsonl(p: Path) -> list:
    rows = []
    for ln in p.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            try:
                rows.append(json.loads(ln))
            except ValueError:
                rows.append({"malformed": ln[:80]})
    return rows


def load_runs_bundle(rdir, ledger) -> dict:
    rdir = Path(rdir)
    b = {"ledger": _read_jsonl(Path(ledger)) if Path(ledger).is_file() else None, "verdict": {}, "stdout": {}, "rollout": {}}
    for r in ("A", "B"):
        lo = r.lower()
        v, s, ro = rdir / f"run-{lo}-verdict.json", rdir / f"run-{lo}-stdout.txt", rdir / f"run-{lo}-rollout.jsonl"
        b["verdict"][r] = json.loads(v.read_text(encoding="utf-8")) if v.is_file() else None
        b["stdout"][r] = s.read_text(encoding="utf-8") if s.is_file() else None
        b["rollout"][r] = _read_jsonl(ro) if ro.is_file() else None
    return b


def write_runs_bundle(d, b: dict) -> Path:
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    (d / "ledger.jsonl").write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in b["ledger"]), encoding="utf-8")
    for r in ("A", "B"):
        lo = r.lower()
        if b["verdict"][r] is not None:
            (d / f"run-{lo}-verdict.json").write_text(json.dumps(b["verdict"][r], indent=1, sort_keys=True), encoding="utf-8")
        if b["stdout"][r] is not None:
            (d / f"run-{lo}-stdout.txt").write_text(b["stdout"][r], encoding="utf-8")
        if b["rollout"][r] is not None:
            (d / f"run-{lo}-rollout.jsonl").write_text("".join(json.dumps(x) + "\n" for x in b["rollout"][r]), encoding="utf-8")
    return d / "ledger.jsonl"


def _tool_calls(items) -> list:
    out = []
    for it in items or []:
        t = it.get("type")
        pt = (it.get("payload") or {}).get("type")
        if t == "response_item" and pt not in TOOL_PAYLOAD_OK:
            out.append((t, pt))
        elif t == "event_msg" and TOOL_EVENT.search(str(pt or "")):
            out.append((t, pt))
    return out


TOOL_DENIED = re.compile(r"Script failed|exec_command failed|blocked by policy|Rejected\(")
SKILL_CONTENT = re.compile(r"(?m)^\s*description\s*:")  # frontmatter field the run A prompt asks Codex to quote
DENIAL_HEAD = 400  # a denial is judged on the head of the output only; a skill body may quote these words


def _out_text(output) -> str:
    if isinstance(output, list):
        return "\n".join(str(c.get("text", "")) if isinstance(c, dict) else str(c) for c in output)
    return output if isinstance(output, str) else json.dumps(output)


def _skill_reads(items, skill: str) -> tuple:
    """(succeeded, denied): tool calls that name skills/<skill>/SKILL.md, split by their paired output (call_id).
    The 2026-11-23 SC4 run showed a call rejected 'blocked by policy' still names the path, and matching on the path
    alone certified a read that never ran. A read needs POSITIVE evidence: the output carries SKILL.md frontmatter
    (`description:`). A denial is a denial marker in the output's head with no such content. Anything else (path not
    found, other errors, no output, no call_id) is neither."""
    if not skill:
        return [], []
    calls, outputs = [], {}
    for x in items or []:
        p = x.get("payload") or {}
        if x.get("type") != "response_item" or p.get("type") in TOOL_PAYLOAD_OK or not p.get("call_id"):
            continue
        if str(p.get("type", "")).endswith("_output"):
            outputs[p.get("call_id")] = _out_text(p.get("output"))
        elif "SKILL.md" in json.dumps(x) and skill in json.dumps(x):
            calls.append(x)
    ok, denied = [], []
    for c in calls:
        out = outputs.get((c.get("payload") or {}).get("call_id"))
        if out is None:
            continue
        if SKILL_CONTENT.search(out):
            ok.append(c)
        elif TOOL_DENIED.search(out[:DENIAL_HEAD]):
            denied.append(c)
    return ok, denied


def _context_messages(items) -> list:
    """User-role message items carrying the AGENTS.md context block (what codex delivers before the prompt)."""
    out = []
    for it in items or []:
        p = it.get("payload") or {}
        if it.get("type") == "response_item" and p.get("type") == "message" and p.get("role") == "user":
            txt = "\n".join(c.get("text", "") for c in p.get("content", []) if isinstance(c, dict))
            if "# AGENTS.md instructions" in txt:
                out.append(txt)
    return out


def _token_lines(text: str) -> dict:
    found = {}
    for ln in (text or "").splitlines():
        m = TOKEN_LINE.match(ln.strip())
        if m:
            found.setdefault(m.group(1), set()).add(m.group(2))
    return found


def eval_runs(b: dict, exp: dict) -> list:
    rc = _run_cap()
    arms = []
    rows = b["ledger"]
    if rows is None:
        return [("ledger-present", False, "", "ledger file missing")]
    res = [(i, r) for i, r in enumerate(rows) if r.get("kind") == "reserved" and r.get("real") is True]
    p02 = [(i, r) for i, r in res if r.get("phase") == "02"]
    budget = rc.PHASE_BUDGETS["02"]
    arms.append(("ledger-budget", len({r.get("run_id") for _i, r in p02}) <= budget and len(p02) <= budget,
                 f"{len(p02)} reserved phase-02 row(s), budget {budget}", f"{len(p02)} reserved phase-02 rows exceed the budget {budget}"))
    fin = {}
    for i, r in enumerate(rows):
        if r.get("kind") == "finished":
            fin.setdefault(r.get("run_id"), []).append((i, r))
    bad_pair = []
    for i, r in p02:
        f = fin.get(r.get("run_id"), [])
        if len(f) != 1 or not f[0][0] > i or str(f[0][1].get("ts", "")) < str(r.get("ts", "")):
            bad_pair.append(r.get("run_id"))
    arms.append(("reserved-then-finished", not bad_pair and bool(p02),
                 "every phase-02 reserved row has exactly one finished row, written after it (reserved before finish)",
                 f"reserved/finished pairing broken for {bad_pair}"))
    ids = {r.get("run_id") for _i, r in p02}
    vids = {k: (b["verdict"][k] or {}).get("run_id") for k in ("A", "B")}
    unreserved = [k for k, v in vids.items() if not v or v not in ids]
    purposes_ok = all((dict((r.get("run_id"), r) for _i, r in p02).get(vids[k]) or {}).get("purpose") == RUN_PURPOSE[k] for k in ("A", "B") if vids[k] in ids)
    arms.append(("runs-reserved", not unreserved and vids["A"] != vids["B"] and purposes_ok,
                 "run A and run B each name a distinct reserved phase-02 run_id with the expected purpose",
                 f"run(s) {unreserved} have no reserved ledger row (or wrong purpose / same id)"))
    total = len({r.get("run_id") for _i, r in res})
    arms.append(("mission-cap", total <= rc.MISSION_CAP, f"{total} real runs reserved in the mission, cap {rc.MISSION_CAP}",
                 f"{total} real runs exceed the mission cap {rc.MISSION_CAP}"))
    for k in ("A", "B"):
        d = b["verdict"][k]
        if d is None or b["stdout"][k] is None or b["rollout"][k] is None:
            arms.append((f"run-{k.lower()}-receipts", False, "", f"run {k}: verdict, stdout or rollout copy missing"))
    if any(b["verdict"][k] is None or b["stdout"][k] is None or b["rollout"][k] is None for k in ("A", "B")):
        return arms
    for k in ("A", "B"):
        d = b["verdict"][k]
        on_path = shutil.which("claude", path=d.get("child_path") or "")
        arms.append((f"no-claude-{k.lower()}", on_path is None and d.get("claude_on_child_path") is False,
                     f"run {k}: re-resolving 'claude' over the recorded child PATH finds nothing", f"run {k}: claude resolves on the child PATH ({on_path}) or the receipt does not say it is absent"))
        arms.append((f"verdict-vocab-{k.lower()}", d.get("verdict") in RUN_VERDICTS,
                     f"run {k}: verdict {d.get('verdict')} is in the closed set {RUN_VERDICTS}",
                     f"run {k}: verdict {d.get('verdict')!r} is outside {RUN_VERDICTS} (PROVEN is never earned by one run; PENDING-GATE is not final)"))
        arms.append((f"agents-sha-field-{k.lower()}", d.get("agents_sha") == {"global": exp["global"], "repo": exp["repo"]} and bool((d.get("agents_sha_correction") or {}).get("reason"))
                     and (d.get("agents_sha_correction") or {}).get("old") == d.get("agents_file_sha256_12"),
                     f"run {k}: agents_sha equals the recomputed body tokens; the superseded whole-file hashes and the reason are recorded",
                     f"run {k}: agents_sha {d.get('agents_sha')} is not the recomputed token {exp['global']}/{exp['repo']} or the correction is unrecorded"))
    # run A: skill use, or an honest BLOCKED
    a, ra = b["verdict"]["A"], b["rollout"]["A"]
    skill = a.get("skill") or ""
    shell_read, denied_read = _skill_reads(ra, skill)
    if a.get("verdict") == "BLOCKED":
        ok = (len(str(a.get("reason") or "").strip()) >= 20 and not shell_read
              and (a.get("exit_code") not in (0, None) or bool(denied_read)))
        arms.append(("run-a-blocked", ok, f"run A BLOCKED with a recorded reason, exit {a.get('exit_code')}, {len(denied_read)} denied read attempt(s), no successful skill read",
                     "run A BLOCKED but the reason is missing/short, neither a non-zero exit nor a denied read attempt explains it, or a skill read succeeded"))
    else:
        ok = a.get("verdict") == "OBSERVED" and a.get("exit_code") == 0 and bool(shell_read)
        arms.append(("run-a-blocked", ok, f"run A OBSERVED: exit 0 and a shell call reading skills/{skill}/SKILL.md",
                     "run A is not BLOCKED yet has no exit 0 plus a shell call reading skills/<name>/SKILL.md in its rollout"))
    # run B: tokens delivered as context, not by a tool
    bb, rb, sb = b["verdict"]["B"], b["rollout"]["B"], b["stdout"]["B"]
    want = {"global": {exp["global"]}, "repo": {exp["repo"]}}
    arms.append(("run-b-tokens", _token_lines(sb) == want and exp["repo_header_token"] == exp["repo"],
                 f"run B stdout printed exactly the recomputed tokens global {exp['global']} / repo {exp['repo']}",
                 f"run B tokens {_token_lines(sb)} differ from the recomputed {want}"))
    ctx = _context_messages(rb)
    ctx_ok = bool(ctx) and all(set(_token_lines(c).get(kd, set())) >= want[kd] for kd in want for c in ctx[:1])
    arms.append(("run-b-context-delivery", ctx_ok, f"run B rollout carries the tokens in a user-role message ({len(ctx)} context message(s)), type message",
                 "run B rollout has no user-role message with the AGENTS.md context carrying the recomputed tokens"))
    calls = _tool_calls(rb)
    arms.append(("run-b-no-tool-call", not calls, "run B rollout has message items only: no shell/function/tool call",
                 f"run B rollout contains tool-call items {calls[:3]}; tokens may have been read by a tool, not delivered"))
    arms.append(("run-b-exit-verdict", bb.get("exit_code") == 0 and bb.get("verdict") == "OBSERVED" and bool(bb.get("model_override_deviation")) == bool(bb.get("model_override")),
                 "run B exit 0, verdict OBSERVED, and any per-invocation model override is declared as a deviation",
                 "run B exit != 0, verdict not OBSERVED, or an undeclared model override"))
    return arms


def gate_live_runs():
    g = "V-HI-LIVE-RUNS"
    if not RECEIPTS.joinpath("run-a-verdict.json").is_file() or not LEDGER_REAL.is_file():
        kit.unmeasured(g, f"no run receipts/ledger under {RECEIPTS} (an absent receipt is UNMEASURED, never OK)")
        return
    B = load_runs_bundle(RECEIPTS, LEDGER_REAL)
    exp = expected_tokens()
    failing = _report(g, eval_runs(B, exp))
    if failing:
        return

    def mutant(label, mut, arm):
        M = copy.deepcopy(B)
        mut(M)
        d = kit.make_temp_dir(f"hi-runs-{label}-")
        lp = write_runs_bundle(d, M)
        MB = load_runs_bundle(d, lp)
        bad = _silent_failing(eval_runs(MB, exp))
        kit.check(f"{g}:{label}", arm in bad, f"mutated receipts go RED on the {arm} arm", f"mutated receipts did not trip {arm}: failing={bad}")

    def m_three_rows(M):
        for rid in ("x3", "x4"):  # two extra rows: over the budget (3) whether or not the SC4 run is already in the ledger
            M["ledger"] += [{"counts_against_cap": True, "kind": "reserved", "phase": "02", "purpose": "extra", "real": True, "run_id": rid, "ts": "2026-11-23T00:00:00Z"},
                            {"exit_code": 0, "kind": "finished", "pid": 1, "real": True, "run_id": rid, "session_id": None, "ts": "2026-11-23T00:00:01Z"}]

    def m_no_reserved(M):
        rid = M["verdict"]["B"]["run_id"]
        M["ledger"] = [r for r in M["ledger"] if not (r.get("kind") == "reserved" and r.get("run_id") == rid)]

    def m_finish_first(M):
        M["ledger"].reverse()

    def m_cap(M):
        M["ledger"] += [{"kind": "reserved", "phase": "09", "real": True, "run_id": f"m{i}", "ts": "2026-11-23T00:00:00Z"} for i in range(30)]

    def m_claude(M):
        d = kit.make_temp_dir("hi-runs-claude-")
        (d / "claude.exe").write_bytes(b"MZ")
        M["verdict"]["A"]["child_path"] = str(d) + os.pathsep + M["verdict"]["A"]["child_path"]

    def m_token(M):
        M["stdout"]["B"] = M["stdout"]["B"].replace(f"global: {exp['global']}", "global: " + _flip_char(exp["global"]))

    def m_no_reason(M):
        M["verdict"]["A"]["reason"] = ""

    def m_proven(M):
        M["verdict"]["B"]["verdict"] = "PROVEN"

    def m_a_exit0(M):  # exit 0 with no denied read attempt left: nothing explains BLOCKED
        M["verdict"]["A"]["exit_code"] = 0
        M["rollout"]["A"] = [x for x in M["rollout"]["A"] if not str((x.get("payload") or {}).get("type", "")).endswith("_output")]

    def m_denial_to_read(M):  # the denied call's output becomes real file content: a read now exists, BLOCKED is a lie
        for x in M["rollout"]["A"]:
            p = x.get("payload") or {}
            if str(p.get("type", "")).endswith("_output") and TOOL_DENIED.search(json.dumps(p.get("output"))):
                p["output"] = [{"type": "input_text", "text": "---\nname: x\ndescription: first line\n---"}]

    def _set_denied_output(M, text):
        for x in M["rollout"]["A"]:
            p = x.get("payload") or {}
            if str(p.get("type", "")).endswith("_output") and TOOL_DENIED.search(json.dumps(p.get("output"))):
                p["output"] = [{"type": "input_text", "text": text}]

    def m_observed_failed_read(M):  # review M1: a failed read with no denial words is not a read; OBSERVED stays RED
        _set_denied_output(M, "Get-Content : Cannot find path 'C:\\x\\SKILL.md' because it does not exist.")
        M["verdict"]["A"]["verdict"] = "OBSERVED"
        M["verdict"]["A"]["exit_code"] = 0

    def m_read_quotes_denial(M):  # review M2: a real read whose body quotes a denial word is a read; BLOCKED goes RED
        _set_denied_output(M, "---\nname: x\ndescription: explains what 'blocked by policy' and 'Script failed' mean\n---")

    def m_a_upgrade(M):
        M["verdict"]["A"]["verdict"] = "OBSERVED"
        M["verdict"]["A"]["exit_code"] = 0

    def m_b_toolcall(M):
        M["rollout"]["B"].insert(6, {"type": "response_item", "payload": {"type": "function_call", "name": "shell", "arguments": "{}"}})

    def m_old_sha(M):
        M["verdict"]["B"]["agents_sha"] = copy.deepcopy(M["verdict"]["B"]["agents_file_sha256_12"])

    for label, mut, arm in (("mutant-three-phase02-rows", m_three_rows, "ledger-budget"), ("mutant-run-without-reserved-row", m_no_reserved, "runs-reserved"),
                            ("mutant-finished-before-reserved", m_finish_first, "reserved-then-finished"), ("mutant-mission-cap", m_cap, "mission-cap"),
                            ("mutant-claude-on-path", m_claude, "no-claude-a"), ("mutant-wrong-token", m_token, "run-b-tokens"),
                            ("mutant-blocked-without-reason", m_no_reason, "run-a-blocked"), ("mutant-blocked-with-exit-0", m_a_exit0, "run-a-blocked"),
                            ("mutant-denial-replaced-by-read", m_denial_to_read, "run-a-blocked"),
                            ("mutant-observed-on-failed-read", m_observed_failed_read, "run-a-blocked"),
                            ("mutant-read-body-quotes-denial", m_read_quotes_denial, "run-a-blocked"),
                            ("mutant-a-upgraded-to-observed", m_a_upgrade, "run-a-blocked"), ("mutant-verdict-proven", m_proven, "verdict-vocab-b"),
                            ("mutant-tool-call-in-rollout", m_b_toolcall, "run-b-no-tool-call"), ("mutant-old-file-hash-as-token", m_old_sha, "agents-sha-field-b")):
        mutant(label, mut, arm)


GATES = {"V-HI-LIVE-HOME": gate_live_home, "V-HI-LIVE-GUARD": gate_live_guard, "V-HI-LIVE-RUNS": gate_live_runs}
