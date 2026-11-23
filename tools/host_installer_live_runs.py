#!/usr/bin/env python3
"""Plan 02-06 Task 2 driver: the two counted real `codex exec` runs, ONLY through modules/host_interop/run_cap.py.

    python tools/host_installer_live_runs.py preflight
    python tools/host_installer_live_runs.py run A
    python tools/host_installer_live_runs.py run B

Each `run` does exactly one reserve -> dispatch (claude off PATH) -> wait -> receipt. There is no retry and no loop
over runs; a refusal or failure is written to the receipt and the process exits. The driver never opens auth.json.
Judging the result is done by the gate (tools/host_installer_gates_live.py, V-HI-LIVE-RUNS) from the saved rollout,
not from the model's prose.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

PP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PP))
sys.path.insert(0, str(PP / "tools"))

from modules.host_interop import run_cap  # noqa: E402

PHASE_DIR = PP / ".planning" / "workstreams" / "host-interop" / "phases" / "02-three-mode-installer-p1"
RECEIPTS = PHASE_DIR / "receipts"
LEDGER = run_cap.DEFAULT_LEDGER
CODEX_HOME = Path(os.path.expanduser("~")) / ".codex"
MANIFEST = CODEX_HOME / ".cpp-host-interop" / "manifest.json"
RUN_DIR = RECEIPTS / "runs"
SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|eyJ[A-Za-z0-9_-]{30,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,})")


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def first_projected_skill() -> str:
    files = json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]
    for p in sorted(files):
        m = re.fullmatch(r"skills/([^/]+)/SKILL\.md", p)
        if m:
            return m.group(1)
    raise SystemExit("no projected skill in the manifest")


def file_sha12(path: Path) -> str:
    """sha256 of the WHOLE on-disk file. NOT the installer token (that is sha256 of the body without the header;
    V-HI-LIVE-RUNS recomputes it via modules.host_interop.agents_md.sha12)."""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def codex_processes(kind: str = "exec") -> list:
    """`exec` = a running `codex exec` (the thing the cap guards; one at a time). `standing` = other codex processes
    such as idle `codex mcp-server` children of other sessions: recorded, never stopped, not a concurrency conflict."""
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "Get-CimInstance Win32_Process | Where-Object { $_.Name -match '^codex' } | ForEach-Object "
                          "{ [string]$_.ProcessId + '|' + $_.CommandLine }"],
                         capture_output=True, text=True, timeout=60).stdout
    rows = [x.strip() for x in out.splitlines() if x.strip()]
    is_exec = [r for r in rows if re.search(r"codex(\.exe)?\"?\s+(-\S+\s+\S+\s+)*exec\b", r)]
    return is_exec if kind == "exec" else [r for r in rows if r not in is_exec]


def write_receipt(name: str, data: dict) -> Path:
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    p = RECEIPTS / name
    p.write_text(json.dumps(data, indent=1, sort_keys=True), encoding="utf-8")
    return p


def preflight() -> dict:
    checks = {}
    checks["manifest_exists"] = MANIFEST.is_file()
    checks["agents_md_global_exists"] = (CODEX_HOME / "AGENTS.md").is_file()
    checks["phase02_reserved_rows"] = run_cap.phase_count(LEDGER, "02")
    checks["mission_real_count"] = run_cap.real_count(LEDGER)
    with run_cap.sanitized_path_env():
        checks["claude_resolves_in_sanitized_path"] = shutil.which("claude")
        checks["child_path"] = os.environ.get("PATH")
    checks["codex_processes"] = codex_processes("exec")
    checks["codex_standing_processes_not_stopped"] = codex_processes("standing")
    prov = run_cap.make_provider(RUN_DIR, CODEX_HOME)
    checks["provider_refusal"] = run_cap.provider_preflight(prov)
    checks["used_today"] = prov.used_today()
    checks["max_per_day"] = prov.max_per_day
    checks["ok"] = bool(checks["manifest_exists"] and checks["agents_md_global_exists"] and checks["phase02_reserved_rows"] < run_cap.PHASE_BUDGETS["02"]
                        and checks["claude_resolves_in_sanitized_path"] is None and not checks["codex_processes"]
                        and not checks["provider_refusal"] and checks["used_today"] < checks["max_per_day"])
    return checks


PROMPTS = {
    "A": ("P2 run A skill use",
          "Task for a read-only check; do not modify any file. 1) List the names of the skills available to you in this session. "
          "2) Confirm whether the skill named '{skill}' is in that list; if it is NOT in your list, reply exactly SKILL-ABSENT and stop. "
          "3) Read its SKILL.md with a shell command (the file is under your Codex home skills directory, skills/{skill}/SKILL.md) "
          "and state the first line of its description field, verbatim. Answer in at most 6 lines."),
    "B": ("P2 run B AGENTS.md",
          "Task for a read-only check; do not run any shell command and do not modify any file. Look only at the AGENTS.md instructions "
          "you were given as context (the global one and the repository one). Print the two lines that contain the marker "
          "'cpp-agents-sha' (one says global, one says repo), verbatim, and nothing else. If you were not given them as context, reply exactly NOT-IN-CONTEXT."),
}


def sessions_snapshot() -> set:
    root = CODEX_HOME / "sessions"
    return {str(p) for p in root.rglob("rollout-*.jsonl")} if root.is_dir() else set()


def redact(text: str) -> tuple:
    n = len(SECRET.findall(text))
    return SECRET.sub("[REDACTED]", text), n


def run(which: str) -> int:
    purpose, tmpl = PROMPTS[which]
    pre = preflight()
    rec = {"run": which, "purpose": purpose, "preflight": pre, "started": now(), "cmd": ["python", "tools/host_installer_live_runs.py", "run", which]}
    if not pre["ok"]:
        rec.update(verdict="BLOCKED", reason="precondition not met: " + json.dumps({k: v for k, v in pre.items() if k != "child_path"}))
        write_receipt(f"run-{which.lower()}-verdict.json", rec)
        print("BLOCKED by precondition; nothing spent")
        return 3
    skill = first_projected_skill()
    prompt = tmpl.format(skill=skill)
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    model = os.environ.get("HI_RUN_MODEL", "")
    argv_prefix = ["codex", "-c", f'model="{model}"'] if model else None  # per-invocation override; config.toml is never edited
    prov = run_cap.make_provider(RUN_DIR, CODEX_HOME, argv_prefix=argv_prefix)
    rec["model_override"] = model or None
    token =f"p2{which.lower()}{int(time.time())}"
    spec = {"prompt": prompt, "root": str(PP), "identity": {"run_token": token}, "epoch_id": f"p2-run-{which.lower()}", "revision": 1}
    before = sessions_snapshot()
    rec.update(skill=skill, prompt=prompt, child_path=pre["child_path"], claude_on_child_path=False,
               agents_file_sha256_12={"global": file_sha12(CODEX_HOME / "AGENTS.md"), "repo": file_sha12(PP / "AGENTS.md")})
    try:
        out = run_cap.run_real(spec, LEDGER, "02", purpose, prov)
    except run_cap.RunRefused as exc:
        rec.update(verdict="BLOCKED", reason=f"RunRefused: {exc}")
        write_receipt(f"run-{which.lower()}-verdict.json", rec)
        print("refused:", exc)
        return 4
    except Exception as exc:  # recorded, never retried
        rec.update(verdict="BLOCKED", reason=f"{type(exc).__name__}: {str(exc)[:300]}")
        write_receipt(f"run-{which.lower()}-verdict.json", rec)
        print("failed:", exc)
        return 5
    handle = out["result"]
    rec.update(run_id=out["run_id"], handle={k: handle.get(k) for k in ("pid", "token", "log", "started_at")})
    t0 = time.time()
    code = None
    proc = prov._procs.get(handle.get("pid"))
    while proc is not None and time.time() - t0 < 540:
        code = proc.poll()
        if code is not None:
            break
        time.sleep(3)
    if proc is not None and code is None:
        prov.cancel(handle)
        rec["timed_out"] = True
    prov.release_lock(spec["epoch_id"])
    rec.update(exit_code=code, wall_s=round(time.time() - t0, 1), finished=now())
    log = Path(handle["log"])
    text, nred = redact(log.read_text(encoding="utf-8", errors="replace")) if log.is_file() else ("", 0)
    (RECEIPTS / f"run-{which.lower()}-stdout.txt").write_text(text, encoding="utf-8")
    after = sessions_snapshot() - before
    saved = []
    for src in sorted(after):
        body, n = redact(Path(src).read_text(encoding="utf-8", errors="replace"))
        dst = RECEIPTS / f"run-{which.lower()}-rollout.jsonl"
        dst.write_text(body, encoding="utf-8")
        saved.append({"source": src, "copy": dst.name, "redactions": n})
    rec.update(rollouts=saved, stdout_copy=f"run-{which.lower()}-stdout.txt", stdout_redactions=nred,
               verdict="PENDING-GATE", note="verdict is derived by V-HI-LIVE-RUNS from the saved rollout, not from this driver")
    write_receipt(f"run-{which.lower()}-verdict.json", rec)
    print(json.dumps({k: rec[k] for k in ("run_id", "exit_code", "wall_s", "rollouts")}, indent=1))
    return 0


def main(argv) -> int:
    if len(argv) >= 2 and argv[1] == "preflight":
        pre = preflight()
        write_receipt("run-preflight.json", {"ts": now(), "cmd": ["python", "tools/host_installer_live_runs.py", "preflight"], **pre})
        print(json.dumps({k: v for k, v in pre.items() if k != "child_path"}, indent=1))
        return 0 if pre["ok"] else 2
    if len(argv) >= 3 and argv[1] == "run" and argv[2] in ("A", "B"):
        return run(argv[2])
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
