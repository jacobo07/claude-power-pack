#!/usr/bin/env python
"""UAEF baseline instrument: benchmark X (W0) and, rerun unchanged, X-prime (W7).

It measures what the CURRENT execution machinery does before `modules/durable_job/` exists:

Workloads (n >= 3 trials each):
  short_sync   a trivial command. The workload where async must NOT be chosen.
  long_sleep   a command that blocks a synchronous caller for seconds.
  repeat_call  the same keyed call dispatched twice: does it run twice (no idempotency)?

Facts (each probe is a measurement, never a hardcoded answer):
  F1  knowledge_acquisition Store.transition ignores lease_owner. Reproduced in a temp DB:
      a stale worker-A completes a job that worker-B re-claimed.
  F2  continuation_transport.write_job renames a temp file with no fsync (read via ast).
  F3  hooks/async_wrapper.js says it writes the hook payload to a temp file, but the code
      discards it. Also records whether any settings file registers it.
  CHILD_WAIT_EXPIRY  gsd_epoch.CHILD_WAIT_S, after which pending children are EXPIRED and
      named lost. Read from source; nothing waits 30 minutes.

Every probe has a two-pole gate in tools/test_uaef_baseline.py: a gate on current code and
a gate for the opposite answer, so an instrument that can only print today's answer fails.
The instrument kills only the child processes it spawned itself (registry below).

Usage:
  python tools/uaef_baseline.py --label X --trials 5 --out vault/programs/uaef/baseline-X.json
  python tools/uaef_baseline.py --check vault/programs/uaef/baseline-X.json
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import inspect
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

SCHEMA = "uaef-baseline/1"
TRIALS_FLOOR = 3
DEFAULT_OUT = REPO / "vault" / "programs" / "uaef" / "baseline-X.json"
STORE_SRC = REPO / "modules" / "knowledge_acquisition" / "store.py"
TRANSPORT_SRC = REPO / "tools" / "continuation_transport.py"
EPOCH_SRC = REPO / "tools" / "gsd_epoch.py"
WRAPPER_SRC = REPO / "hooks" / "async_wrapper.js"
ROUTER_SRC = REPO / "modules" / "durable_job" / "router.py"
CHOICES = ("sync", "background", "durable_job")


# ------------------------------------------------------------------ helpers
def _sha256(path: Path) -> str | None:
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def _rel(path) -> str:
    """Repo-relative path; outside the repo only the basename (never a home path)."""
    p = Path(path).resolve()
    try:
        return p.relative_to(REPO).as_posix()
    except ValueError:
        return p.name


def _settings_display(path) -> str:
    """Settings files: repo-relative, or `~/...` under home, so the row says WHICH file was scanned."""
    p = Path(path).resolve()
    try:
        return p.relative_to(REPO).as_posix()
    except ValueError:
        try:
            return "~/" + p.relative_to(Path.home().resolve()).as_posix()
        except ValueError:
            return p.name


def _ms(t0: float) -> float:
    return round((time.perf_counter() - t0) * 1000.0, 3)


# ------------------------------------------------- spawned-process registry
_SPAWNED: list[subprocess.Popen] = []


def _spawn(argv: list[str], **kw) -> subprocess.Popen:
    """Start a child and remember it. Only children started here are ever killed."""
    kw.setdefault("stdin", subprocess.DEVNULL)
    kw.setdefault("stdout", subprocess.DEVNULL)
    kw.setdefault("stderr", subprocess.DEVNULL)
    p = subprocess.Popen(argv, **kw)
    _SPAWNED.append(p)
    return p


def _reap() -> dict:
    """Kill and wait the still-running children of THIS run's registry, nothing else."""
    killed = 0
    for p in _SPAWNED:
        if p.poll() is None:
            p.kill()
            killed += 1
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
    out = {"spawned": len(_SPAWNED), "killed_at_exit": killed,
           "leaked": sum(1 for p in _SPAWNED if p.poll() is None)}
    _SPAWNED.clear()
    return out


# ------------------------------------------------------------------- F1
def probe_f1(workdir, store_cls=None) -> dict:
    """Reproduce a stale completion: worker-A's lease expires, worker-B re-claims, worker-A
    completes. UNFENCED when the store accepts it, FENCED when it refuses it."""
    row = {"id": "F1", "method": "reproduced", "verdict": "UNMEASURED", "evidence": {}, "source": None}
    workdir = Path(workdir)
    store = None
    try:
        from modules.knowledge_acquisition.corpus_parser import parse_corpus
        from modules.knowledge_acquisition.models import JobState
        from modules.knowledge_acquisition.raw_vault import RawVault
        from modules.knowledge_acquisition.store import Store
        cls = store_cls or Store
        lines, start = inspect.getsourcelines(cls.transition)
        row["source"] = f"{_rel(inspect.getsourcefile(cls.transition))}:{start}-{start + len(lines) - 1}"
        corpus = workdir / "c.md"
        corpus.write_text("## Fam A\n1. Pregunta numero 1?\n\n", encoding="utf-8")
        parsed = parse_corpus(corpus, "UAEFB", expected_count=1)
        store = cls(workdir / "kacq.db", RawVault(workdir / "raw"))
        store.ingest_corpus(parsed)
        a = store.claim_next("worker-A", lease_seconds=1)
        if a is None:
            raise RuntimeError("worker-A claim returned None")
        pid = a.prompt_id
        past = (datetime.now(timezone.utc) - timedelta(seconds=60)).isoformat()
        store.con.execute("UPDATE job SET lease_expires_at=? WHERE prompt_id=?", (past, pid))
        recovered = store.recover_expired_leases()
        b = store.claim_next("worker-B")
        if b is None or b.prompt_id != pid:
            raise RuntimeError(f"worker-B re-claim failed (recovered={recovered})")
        owner_before = store.con.execute("SELECT lease_owner FROM job WHERE prompt_id=?", (pid,)).fetchone()[0]
    except Exception as exc:  # noqa: BLE001 -- a failed setup is recorded UNMEASURED, never classified
        row["evidence"]["setup_error"] = f"{exc.__class__.__name__}: {exc}"[:300]
        if store is not None:
            store.close()
        return row
    try:
        stale_error = None
        try:
            store.transition(pid, JobState.COMPLETE, reason="stale completion", actor="worker-A")
        except Exception as exc:  # noqa: BLE001 -- the refusal IS the measurement
            stale_error = exc.__class__.__name__
        final = store.con.execute("SELECT state, lease_owner FROM job WHERE prompt_id=?", (pid,)).fetchone()
        events = [list(r) for r in store.con.execute(
            "SELECT from_state, to_state, actor, reason FROM event WHERE prompt_id=? ORDER BY rowid", (pid,))]
    finally:
        store.close()
    final_state, final_owner = final[0], final[1]
    row["evidence"] = {"lease_owner_before_stale_call": owner_before, "stale_call_error": stale_error,
                       "final_state": final_state, "final_lease_owner": final_owner, "events": events}
    if stale_error is None and final_state == "COMPLETE" and owner_before == "worker-B":
        row["verdict"] = "UNFENCED"
    elif stale_error is not None and final_state == "RUNNING" and final_owner == "worker-B":
        row["verdict"] = "FENCED"
    else:
        row["evidence"]["reason"] = "outcome matches neither pole"
    return row


# ------------------------------------------------------------------- F2
def _callee(node: ast.Call) -> str:
    f = node.func
    if isinstance(f, ast.Attribute):
        return f.attr
    if isinstance(f, ast.Name):
        return f.id
    return ""


def probe_f2(source_path=TRANSPORT_SRC, func: str = "write_job") -> dict:
    """Does `func` fsync before it renames? Read via ast, never imported."""
    row = {"id": "F2", "method": "source-read", "verdict": "UNMEASURED", "evidence": {},
           "source": _rel(source_path)}
    try:
        tree = ast.parse(Path(source_path).read_text(encoding="utf-8"))
    except (OSError, SyntaxError) as exc:
        row["evidence"]["reason"] = f"{exc.__class__.__name__}: {exc}"[:300]
        return row
    fn = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == func), None)
    if fn is None:
        row["verdict"] = f"NOT_FOUND:{func}"
        return row
    calls = sorted((n for n in ast.walk(fn) if isinstance(n, ast.Call)), key=lambda n: (n.lineno, n.col_offset))
    fsync = [c.lineno for c in calls if _callee(c).endswith("fsync")]
    rename = next((c.lineno for c in calls if _callee(c) in ("replace", "rename")), None)
    write = next((c.lineno for c in calls if _callee(c) in ("write_text", "write_bytes", "write", "dump")), None)
    row["verdict"] = "FSYNC_PRESENT" if fsync else "NO_FSYNC"
    row["evidence"] = {"function": func, "function_lines": [fn.lineno, fn.end_lineno],
                       "write_call_line": write, "rename_call_line": rename, "fsync_call_lines": fsync}
    row["source"] = f"{_rel(source_path)}:{fn.lineno}-{fn.end_lineno}"
    return row


# ----------------------------------------------------------- CHILD_WAIT_S
def _num(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult)):
        a, b = _num(node.left), _num(node.right)
        return {ast.Add: a + b, ast.Sub: a - b, ast.Mult: a * b}[type(node.op)]
    raise ValueError(f"unsupported expression {ast.dump(node)[:80]}")


def probe_child_wait(source_path=EPOCH_SRC) -> dict:
    row = {"id": "CHILD_WAIT_EXPIRY", "method": "source-read", "waited": False,
           "verdict": "UNMEASURED", "evidence": {}, "source": _rel(source_path)}
    try:
        tree = ast.parse(Path(source_path).read_text(encoding="utf-8"))
    except (OSError, SyntaxError) as exc:
        row["evidence"]["reason"] = f"{exc.__class__.__name__}: {exc}"[:300]
        return row
    assign = None
    for n in tree.body:
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "CHILD_WAIT_S" for t in n.targets):
            assign = n
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) and n.target.id == "CHILD_WAIT_S":
            assign = n
    if assign is None:
        row["verdict"] = "NOT_FOUND:CHILD_WAIT_S"
        return row
    try:
        value = _num(assign.value)
    except (ValueError, KeyError) as exc:
        row["evidence"]["reason"] = str(exc)
        return row
    value = int(value) if float(value).is_integer() else value
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    expired_line = None
    if "child_work" in funcs:
        expired_line = next((c.lineno for c in ast.walk(funcs["child_work"])
                             if isinstance(c, ast.Constant) and c.value == "EXPIRED"), None)
    named_lost, branch = False, None
    if "decide_turn_end" in funcs:
        for n in ast.walk(funcs["decide_turn_end"]):
            if isinstance(n, ast.If) and any(isinstance(c, ast.Constant) and c.value == "EXPIRED"
                                             for c in ast.walk(n.test)):
                for s in ast.walk(ast.Module(body=n.body, type_ignores=[])):
                    if isinstance(s, ast.Assign) and any(
                            isinstance(t, ast.Subscript) and isinstance(t.slice, ast.Constant)
                            and t.slice.value == "children_lost" for t in s.targets):
                        named_lost, branch = True, [n.lineno, n.end_lineno]
    row["verdict"] = f"EXPIRES_AFTER_S={value}"
    row["evidence"] = {"value_s": value, "assignment_line": assign.lineno, "expired_verdict_line": expired_line,
                       "expired_children_named_lost": named_lost, "lost_branch_lines": branch}
    row["source"] = f"{_rel(source_path)}:{assign.lineno}"
    return row


# ------------------------------------------------------------------- F3
def _default_settings() -> list[Path]:
    home = Path.home() / ".claude"
    return [home / "settings.json", home / "settings.local.json",
            REPO / ".claude" / "settings.json", REPO / ".claude" / "settings.local.json"]


def probe_f3(source_path=WRAPPER_SRC, settings_paths=None, tests_dir=None) -> dict:
    """Header claim vs code, plus registration. Settings files may hold credentials: only
    path / exists / contains is recorded, never any of their content."""
    row = {"id": "F3", "method": "source-read", "verdict": "UNMEASURED", "evidence": {}, "source": _rel(source_path)}
    try:
        text = Path(source_path).read_text(encoding="utf-8")
    except OSError as exc:
        row["evidence"]["reason"] = f"{exc.__class__.__name__}: {exc}"[:300]
        return row
    header_line = None
    hm = re.search(r"/\*\*.*?\*/", text, re.S)
    if hm:
        cm = re.search(r"writes it to a temp file", hm.group(), re.I)
        if cm:
            header_line = text.count("\n", 0, hm.start() + cm.start()) + 1
    code = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group()), text, flags=re.S)
    code = re.sub(r"//[^\n]*", "", code)
    read = re.search(r"readFileSync\(\s*0\s*\)", code)
    bound = re.search(r"(?:const|let|var)\s+(\w+)\s*=\s*fs\.readFileSync\(\s*0", code)
    if bound and re.search(r"writeFileSync\([^)]*\b" + re.escape(bound.group(1)) + r"\b", code):
        code_verdict = "WRITTEN"
    elif read:
        code_verdict = "DISCARDED"
    else:
        code_verdict = "NOT_FOUND"
    stdin_line = code.count("\n", 0, read.start()) + 1 if read else None
    settings = []
    for sp in (settings_paths if settings_paths is not None else _default_settings()):
        sp = Path(sp)
        exists = sp.is_file()
        contains = None
        if exists:
            try:
                contains = "async_wrapper" in sp.read_text(encoding="utf-8", errors="replace")
            except OSError:
                contains = None
        settings.append({"path": _settings_display(sp), "exists": exists, "contains": contains})
    reg = "REGISTERED" if any(s["contains"] for s in settings) else "UNREGISTERED"
    tdir = Path(tests_dir) if tests_dir else REPO / "tools"
    me = Path(__file__).resolve().parent / "test_uaef_baseline.py"
    tests = sorted(_rel(t) for t in tdir.glob("test_*.py")
                   if t.resolve() != me and "async_wrapper" in t.read_text(encoding="utf-8", errors="replace"))
    row["verdict"] = f"{code_verdict}/{reg}"
    row["evidence"] = {"header_claims_payload_written": header_line is not None, "header_claim_line": header_line,
                       "code": code_verdict, "stdin_read_line": stdin_line, "registration": reg,
                       "settings_scanned": settings, "tests_referencing": tests,
                       "tests_referencing_note": "excludes this instrument's own gate"}
    return row


# ------------------------------------------------------------- workloads
def _router_state() -> str:
    return "PRESENT" if ROUTER_SRC.exists() else "ABSENT"


def _choose(chooser, workload: str, median_ms: float):
    """Ask an operator-named chooser for a modality. Returns (chosen, error_reason)."""
    p = _spawn([sys.executable, str(chooser)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    payload = json.dumps({"workload": workload, "median_ms": median_ms, "side_effect": "none", "idempotent": True})
    try:
        out, _ = p.communicate(payload.encode("utf-8"), timeout=30)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait(timeout=10)
        return None, "chooser timed out (30 s)"
    word = out.decode("utf-8", "replace").strip()
    if p.returncode != 0:
        return None, f"chooser exit {p.returncode}"
    if word not in CHOICES:
        return None, f"chooser printed {word[:40]!r}"
    return word, None


def _modality(workload: str, row: dict, chooser) -> None:
    if chooser is None:
        row.update(chooser=_router_state(), chooser_path=None, chosen_modality=None, modality_verdict="NO_CHOOSER")
        return
    chosen, err = _choose(chooser, workload, row["median"]["sync_ms"])
    row.update(chooser="SCORED", chooser_path=_rel(chooser), chosen_modality=chosen)
    if err:
        row.update(modality_verdict="CHOOSER_ERROR", chooser_error=err)
    elif workload == "short_sync":
        row["modality_verdict"] = "CORRECT" if chosen == "sync" else "WRONG_ASYNC"
    else:
        row["modality_verdict"] = "WRONG_SYNC" if chosen == "sync" else "CORRECT"


def _timed_trials(argv: list[str], trials: int) -> list[dict]:
    out = []
    for _ in range(trials):
        t0 = time.perf_counter()
        subprocess.run(argv, timeout=60, capture_output=True)
        sync_ms = _ms(t0)
        t0 = time.perf_counter()
        p = _spawn(argv)
        blocked = _ms(t0)
        p.wait(timeout=60)
        out.append({"sync_ms": sync_ms, "bg_caller_blocked_ms": blocked, "bg_total_ms": _ms(t0)})
    return out


def _median(trials: list[dict]) -> dict:
    return {k: round(statistics.median(t[k] for t in trials), 3) for k in trials[0]}


def measure_short_sync(trials: int, chooser=None) -> dict:
    t = _timed_trials([sys.executable, "-c", "pass"], trials)
    row = {"id": "short_sync", "n": len(t), "trials": t, "median": _median(t),
           "expected_modality": "sync", "async_must_not_be_chosen": True}
    _modality("short_sync", row, chooser)
    return row


def measure_long_sleep(trials: int, sleep_s: float = 2.0, chooser=None) -> dict:
    t = _timed_trials([sys.executable, "-c", f"import time; time.sleep({sleep_s})"], trials)
    row = {"id": "long_sleep", "n": len(t), "trials": t, "median": _median(t), "sleep_s": sleep_s,
           "expected_modality": "background_or_durable"}
    _modality("long_sleep", row, chooser)
    return row


_APPEND = "import sys; f=open(sys.argv[1],'a',encoding='utf-8'); f.write('x\\n'); f.close()"


def _dispatch_current(key: str, argv: list[str]) -> None:
    """Today's path: a plain synchronous run. No registry, so the key is ignored."""
    subprocess.run(argv, timeout=60, capture_output=True)


def measure_repeat_call(trials: int, dispatch=None) -> dict:
    d = dispatch or _dispatch_current
    rows = []
    for i in range(trials):
        tdir = Path(tempfile.mkdtemp(prefix="uaef-repeat-"))
        try:
            marker = tdir / "marker.txt"
            marker.write_text("", encoding="utf-8")
            argv = [sys.executable, "-c", _APPEND, str(marker)]
            key = f"uaefb-repeat-{i}"
            d(key, argv)
            d(key, argv)
            n = len([ln for ln in marker.read_text(encoding="utf-8").splitlines() if ln.strip()])
            rows.append({"key": key, "executions": n, "duplicates": max(0, n - 1)})
        finally:
            shutil.rmtree(tdir, ignore_errors=True)
    if all(r["executions"] > 1 for r in rows):
        verdict = "DUPLICATES"
    elif all(r["executions"] == 1 for r in rows):
        verdict = "IDEMPOTENT"
    else:
        verdict = "MIXED"
    name = "subprocess.run (no job registry)" if dispatch is None else getattr(d, "__name__", type(d).__name__)
    return {"id": "repeat_call", "n": len(rows), "trials": rows, "verdict": verdict, "dispatcher": name}


# ---------------------------------------------------------------- report
def _git_head() -> str:
    git = shutil.which("git") or ("C:/Program Files/Git/cmd/git.exe"
                                  if Path("C:/Program Files/Git/cmd/git.exe").exists() else None)
    if not git:
        return "UNMEASURED"
    try:
        r = subprocess.run([git, "-C", str(REPO), "rev-parse", "HEAD"], timeout=15, capture_output=True, text=True)
        return r.stdout.strip() or "UNMEASURED"
    except (OSError, subprocess.SubprocessError):
        return "UNMEASURED"


def build_report(label: str = "X", trials: int = TRIALS_FLOOR, chooser=None, sleep_s: float = 2.0) -> dict:
    hygiene = None
    f1_dir = Path(tempfile.mkdtemp(prefix="uaef-f1-"))
    try:
        workloads = [measure_short_sync(trials, chooser), measure_long_sleep(trials, sleep_s, chooser),
                     measure_repeat_call(trials)]
        facts = [probe_f1(f1_dir), probe_f2(), probe_f3(), probe_child_wait()]
    finally:
        hygiene = _reap()
        shutil.rmtree(f1_dir, ignore_errors=True)
    sources = [STORE_SRC, TRANSPORT_SRC, EPOCH_SRC, WRAPPER_SRC]
    return {
        "schema": SCHEMA, "label": label,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git_head": _git_head(),
        "host": {"platform": platform.platform(), "python": platform.python_version()},
        "instrument": {"path": "tools/uaef_baseline.py", "sha256": _sha256(Path(__file__))},
        "measured_sources": [{"path": _rel(s), "sha256": _sha256(s)} for s in sources],
        "trials_requested": trials,
        "workloads": workloads, "facts": facts, "process_hygiene": hygiene,
    }


def write_report(report: dict, out) -> Path:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, out)
    return out


def _summary_lines(report: dict) -> list[str]:
    lines = []
    for w in report["workloads"]:
        if w["id"] == "repeat_call":
            lines.append(f"repeat_call n={w['n']} {w['verdict']}")
        else:
            m = w["median"]
            lines.append(f"{w['id']} n={w['n']} median sync_ms={m['sync_ms']} bg_blocked_ms="
                         f"{m['bg_caller_blocked_ms']} chooser={w['chooser']} {w['modality_verdict']}")
    for f in report["facts"]:
        lines.append(f"{f['id']} {f['verdict']}")
    h = report["process_hygiene"]
    lines.append(f"process_hygiene spawned={h['spawned']} killed_at_exit={h['killed_at_exit']} leaked={h['leaked']}")
    return lines


CHECK_WORKLOADS = ("short_sync", "long_sleep", "repeat_call")
CHECK_FACTS = ("F1", "F2", "F3", "CHILD_WAIT_EXPIRY")


def check_report(report: dict) -> list[tuple[str, bool, str]]:
    """Validate a recorded baseline. Never measures and never writes. Returns (row, ok, reason)."""
    rows: list[tuple[str, bool, str]] = []

    def add(row, ok, reason=""):
        rows.append((row, bool(ok), "" if ok else reason))

    add("schema", report.get("schema") == SCHEMA, f"schema={report.get('schema')!r}")
    label = report.get("label")
    add("label", isinstance(label, str) and label.strip(), f"label={label!r}")
    sha = (report.get("instrument") or {}).get("sha256")
    add("instrument_sha256", isinstance(sha, str) and len(sha) == 64
        and all(c in "0123456789abcdef" for c in sha.lower()), f"sha256={sha!r}")
    by_id = {w.get("id"): w for w in report.get("workloads") or [] if isinstance(w, dict)}
    ss = by_id.get("short_sync")
    add("short_sync_present", ss is not None and ss.get("expected_modality") == "sync",
        "missing" if ss is None else f"expected_modality={ss.get('expected_modality')!r}")
    for wid in CHECK_WORKLOADS:
        w = by_id.get(wid)
        if w is None:
            add(f"workload:{wid}", False, "missing")
            continue
        n, trials = w.get("n"), w.get("trials")
        ok = isinstance(n, int) and n >= TRIALS_FLOOR and isinstance(trials, list) and len(trials) == n
        add(f"workload:{wid}", ok, f"n={n!r} trials={len(trials) if isinstance(trials, list) else None}"
            f" floor={TRIALS_FLOOR}")
    facts = {f.get("id"): f for f in report.get("facts") or [] if isinstance(f, dict)}
    for fid in CHECK_FACTS:
        f = facts.get(fid)
        v = None if f is None else f.get("verdict")
        ok = isinstance(v, str) and v and v != "UNMEASURED" and not v.startswith("NOT_FOUND")
        add(f"fact:{fid}", ok, "missing" if f is None else f"verdict={v!r}")
    cw = facts.get("CHILD_WAIT_EXPIRY") or {}
    waited = cw.get("waited", (cw.get("evidence") or {}).get("waited"))
    add("child_wait_not_waited", waited is False, f"waited={waited!r}")
    leaked = (report.get("process_hygiene") or {}).get("leaked")
    add("hygiene", leaked == 0, f"leaked={leaked!r}")
    return rows


def run_check(path) -> int:
    p = Path(path)
    try:
        report = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(report, dict):
            raise ValueError("top level is not an object")
    except (OSError, ValueError) as e:
        print(f"FAIL load {type(e).__name__}: {e}")
        return 1
    rows = check_report(report)
    for row, ok, reason in rows:
        print(f"PASS {row}" if ok else f"FAIL {row} {reason}")
    recorded = (report.get("instrument") or {}).get("sha256")
    print(f"INFO instrument_sha_matches_current={recorded == _sha256(Path(__file__))}")
    return 0 if all(ok for _, ok, _ in rows) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", metavar="PATH", default=None, help="validate a recorded baseline; never measures")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--label", default="X")
    ap.add_argument("--trials", type=int, default=TRIALS_FLOOR)
    ap.add_argument("--chooser", default=None, help="python file that prints sync|background|durable_job")
    ap.add_argument("--sleep-s", type=float, default=2.0)
    a = ap.parse_args(argv)
    if a.check is not None:
        return run_check(a.check)
    if a.trials < TRIALS_FLOOR:
        print(f"REFUSED: n>={TRIALS_FLOOR} trials required per workload (got {a.trials})", file=sys.stderr)
        return 2
    report = build_report(a.label, a.trials, a.chooser, a.sleep_s)
    out = write_report(report, a.out)
    for line in _summary_lines(report):
        print(line)
    print(f"written {_rel(out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
