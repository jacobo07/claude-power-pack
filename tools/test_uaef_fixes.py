"""V-UAEF-FIX-*: the three reality-scan defects (F1, F2, F3) are fixed, each proven by the
baseline instrument reading the opposite pole on the CURRENT code.

The committed baseline X (vault/programs/uaef/baseline-X.json) is never touched: these gates
call the probes directly and write nothing outside temp dirs.

Run: python tools/test_uaef_fixes.py   (exit 0 = every gate PASS)
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

import uaef_baseline as ub  # noqa: E402

RESULTS: list[tuple[str, bool, str]] = []
NODE_WAIT_S = 15.0


def gate(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, ok, detail))
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".rstrip())


def _claimed_store(tmp: Path):
    """A store whose single job is RUNNING under worker-B after worker-A's lease was recovered."""
    from modules.knowledge_acquisition.corpus_parser import parse_corpus
    from modules.knowledge_acquisition.raw_vault import RawVault
    from modules.knowledge_acquisition.store import Store
    corpus = tmp / "c.md"
    corpus.write_text("## Fam A\n1. Pregunta numero 1?\n\n", encoding="utf-8")
    store = Store(tmp / "kacq.db", RawVault(tmp / "raw"))
    store.ingest_corpus(parse_corpus(corpus, "UAEFF", expected_count=1))
    a = store.claim_next("worker-A", lease_seconds=1)
    past = (datetime.now(timezone.utc) - timedelta(seconds=60)).isoformat()
    store.con.execute("UPDATE job SET lease_expires_at=? WHERE prompt_id=?", (past, a.prompt_id))
    store.recover_expired_leases()
    b = store.claim_next("worker-B")
    return store, b.prompt_id


def f1_gates() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="uaef-fix-f1-"))
    try:
        (tmp / "probe").mkdir()
        row = ub.probe_f1(tmp / "probe")
        gate("V-UAEF-FIX-F1-FENCED", row["verdict"] == "FENCED",
             f"verdict={row['verdict']} err={row['evidence'].get('stale_call_error')}"
             f" setup={row['evidence'].get('setup_error')}")
        from modules.knowledge_acquisition.models import JobState
        for actor, name in (("worker-B", "V-UAEF-FIX-F1-HOLDER-OK"), ("owner", "V-UAEF-FIX-F1-OWNER-OK")):
            sub = tmp / actor
            sub.mkdir()
            store, pid = _claimed_store(sub)
            try:
                store.transition(pid, JobState.COMPLETE, reason="t", actor=actor)
                state = store.con.execute("SELECT state FROM job WHERE prompt_id=?", (pid,)).fetchone()[0]
                gate(name, state == "COMPLETE", f"state={state}")
            except Exception as exc:  # noqa: BLE001 -- a refusal here IS the failure being tested
                gate(name, False, f"{exc.__class__.__name__}: {exc}")
            finally:
                store.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def f2_gates() -> None:
    row = ub.probe_f2()
    gate("V-UAEF-FIX-F2-FSYNC", row["verdict"] == "FSYNC_PRESENT",
         f"verdict={row['verdict']} fsync_lines={row['evidence'].get('fsync_call_lines')}")
    import continuation_transport as ct
    tmp = Path(tempfile.mkdtemp(prefix="uaef-fix-f2-"))
    real = ct.job_path
    try:
        ct.job_path = lambda cid: tmp / f"{cid}.json"
        p = ct.write_job("sid-1", "continue", "hello", None, "", "cid-1")
        job = json.loads(p.read_text(encoding="utf-8"))
        leftovers = list(tmp.glob("*.tmp"))
        gate("V-UAEF-FIX-F2-ROUNDTRIP", job.get("text") == "hello" and job.get("cid") == "cid-1" and not leftovers,
             f"text={job.get('text')!r} tmp_left={len(leftovers)}")
    finally:
        ct.job_path = real
        shutil.rmtree(tmp, ignore_errors=True)


def f3_gates() -> None:
    row = ub.probe_f3(settings_paths=[])
    code = row["evidence"].get("code")
    gate("V-UAEF-FIX-F3-WRITTEN", code == "WRITTEN", f"code={code}")
    node = shutil.which("node")
    if node is None:
        gate("V-UAEF-FIX-F3-DELIVERED", False, "node not on PATH (cannot drive the real wrapper)")
        return
    tmp = Path(tempfile.mkdtemp(prefix="uaef-fix-f3-"))
    try:
        marker = tmp / "got.txt"
        child = tmp / "child.py"
        child.write_text(
            "import os,pathlib,sys\n"
            "p=os.environ.get('PP_HOOK_PAYLOAD_FILE','')\n"
            "data=pathlib.Path(p).read_text(encoding='utf-8') if p else '<none>'\n"
            f"pathlib.Path(r'{marker}').write_text(data,encoding='utf-8')\n", encoding="utf-8")
        payload = json.dumps({"hook_event_name": "SessionStart", "probe": "uaef-f3"})
        t0 = time.monotonic()
        proc = subprocess.run([node, str(REPO / "hooks" / "async_wrapper.js"), "--", sys.executable, str(child)],
                              input=payload, text=True, capture_output=True, timeout=30)
        wrapper_ms = (time.monotonic() - t0) * 1000
        deadline = time.monotonic() + NODE_WAIT_S
        while not marker.exists() and time.monotonic() < deadline:
            time.sleep(0.1)
        got = marker.read_text(encoding="utf-8") if marker.exists() else None
        gate("V-UAEF-FIX-F3-DELIVERED", proc.returncode == 0 and got == payload,
             f"rc={proc.returncode} wrapper_ms={wrapper_ms:.0f} child_got={'payload' if got == payload else got!r}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def baseline_untouched() -> None:
    out = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--", "vault/programs/uaef/baseline-X.json"],
                         capture_output=True, text=True)
    gate("V-UAEF-FIX-BASELINE-UNTOUCHED", out.returncode == 0 and out.stdout.strip() == "",
         f"rc={out.returncode} porcelain={out.stdout.strip()!r}")


def main() -> int:
    f1_gates()
    f2_gates()
    f3_gates()
    baseline_untouched()
    failed = [n for n, ok, _ in RESULTS if not ok]
    print(f"\n{len(RESULTS) - len(failed)} passed, {len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
