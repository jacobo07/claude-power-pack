#!/usr/bin/env python
"""job.py -- CLI over the Certified Durable Job Primitive (modules/durable_job).

  enqueue  --mission M --kind K --key KEY --input-version V [--class pure] [--timeout S]
           [--depends-on ID ...] -- CMD ARGS...
  status   JOB_ID [--json]
  list     [--mission M] [--state S ...] [--json]
  cancel   JOB_ID [--reason R] [--json]
  run      JOB_ID [--worker W] [--lease S]       admit (W4 backpressure), claim, run locally, record the outcome
                                                   (a `remote:` worker is refused on this inline path: use --adapter remote)
  admit    [--json]                              QUEUED -> ADMITTED under the RAM/CPU cap; prints the cap readout
  results  JOB_ID [--json]
  ack      RESULT_ID --consumer C --kind delivered|consumed
  recover                                          lease-expired RUNNING jobs -> QUEUED / OUTCOME_UNKNOWN
  route    [--class pure] [--has-dependents] [--outlive-session] [--json] -- CMD...
                                                   W4 router: SYNC / BACKGROUND / DURABLE and the rule that fired
  priors   build|show|eval|rollback [--json] [--projects-dir D] [--project P] [--since-days N] [--version V]
           [--report PATH]                         W6 learned duration priors (held-out BETTER only feed the
                                                   router); CPP_DURABLE_JOB_PRIORS=off makes the router ignore them

--db PATH (or env CPP_DURABLE_JOB_DB) selects the store; default ~/.claude/state/durable_jobs.sqlite3.
JSON contract (W5, frozen as uaef.job.v1 for Orca X): every --json emission carries `schema_version`;
status/list/cancel/results follow modules/durable_job/contract/job_v1.schema.json; an unknown id prints a
JSON `error` and exits 2. Pinned by tools/test_durable_job_contract.py (V-DJ-CONTRACT-*).

`run` records the child's process identity (pid, creation time, cmdline sha256), kills the whole
tree on timeout, and stores stdout as an immutable result. Exit 0 from the child means the
process succeeded, not that its objective was verified: the manifest says `verified: false`.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from modules.durable_job import admission, priors, procident, router  # noqa: E402
from modules.durable_job import contract  # noqa: E402 -- uaef.job.v1, the frozen Orca X shape (W5)
from modules.durable_job.contract import checker as contract_checker  # noqa: E402,F401 -- wired by name (liveness)
from modules.durable_job.store import (  # noqa: E402
    ADMITTED, FAILED, JOB_CLASSES, PURE, QUEUED, SUCCEEDED, DurableJobError, DurableJobStore,
)

EXIT_OK, EXIT_REFUSED, EXIT_JOB_FAILED = 0, 2, 1
CONTRACT = "cpp-job-cli/1"
_REFUSE_REMOTE_WORKER_INLINE = True  # mutation-drill switch (tests only): False lets an inline remote: worker run


def _print(obj, as_json: bool) -> None:
    if as_json:
        if isinstance(obj, dict):
            obj = {"schema_version": contract.SCHEMA_VERSION, **obj}
        print(json.dumps(obj, sort_keys=True, default=str))
    elif isinstance(obj, dict):
        for k in sorted(obj):
            print(f"{k}: {obj[k]}")
    else:
        for row in obj:
            print(f"{row['job_id']}  {row['state']:<16} {row['job_class']:<21} {row['mission_id']}/{row['kind']}")


def cmd_enqueue(st: DurableJobStore, a) -> int:
    argv = list(a.cmd or [])
    if argv and argv[0] == "--":
        argv = argv[1:]
    jid, created = st.enqueue(a.mission, a.kind, a.key, a.input_version, a.job_class,
                              payload={"argv": argv}, depends_on=a.depends_on or (), timeout_s=a.timeout)
    _print({"contract": CONTRACT, "job_id": jid, "created": created, "state": st.get(jid)["state"]}, a.json)
    return EXIT_OK


def _not_found(a) -> int:
    """Unknown job id: JSON error on stdout with --json (uaef.job.v1), the stderr line otherwise."""
    if getattr(a, "json", False):
        _print(contract.error_view("not_found", f"no job {a.job_id}"), True)
    else:
        print(f"no job {a.job_id}", file=sys.stderr)
    return EXIT_REFUSED


def cmd_status(st, a) -> int:
    job = st.get(a.job_id)
    if job is None:
        return _not_found(a)
    job = contract.job_view(st, job)
    job["contract"] = CONTRACT
    job["attempts_detail"] = st.attempts(a.job_id)
    job["blocking_deps"] = st.blocking_deps(a.job_id)
    job["timings"] = st.phase_timings(a.job_id)
    _print(job, a.json)
    return EXIT_OK


def cmd_list(st, a) -> int:
    rows = st.list(mission_id=a.mission, states=a.state)
    if a.json:
        _print({"contract": CONTRACT, "jobs": [contract.job_view(st, r) for r in rows]}, True)
    else:
        _print(rows, False)
    return EXIT_OK


def cmd_cancel(st, a) -> int:
    job = st.get(a.job_id)
    if job is None:
        return _not_found(a)
    state = st.request_cancel(a.job_id, actor="job.py", reason=a.reason or "")
    _print({"contract": CONTRACT, **contract.cancel_view(a.job_id, job["state"], state), "cancel_requested": True},
           a.json)
    return EXIT_OK


def cmd_results(st, a) -> int:
    job = st.get(a.job_id)
    if job is None:
        a.json = True  # results always prints JSON, so its error does too
        return _not_found(a)
    rows = st.results(a.job_id)
    for r in rows:
        r["acks"] = st.acks(r["result_id"])
    _print({**contract.job_view(st, job), "contract": CONTRACT, "results": rows}, True)
    return EXIT_OK


def cmd_ack(st, a) -> int:
    st.ack(a.result_id, a.consumer, a.kind)
    _print({"contract": CONTRACT, "result_id": a.result_id, "consumer": a.consumer, "kind": a.kind}, a.json)
    return EXIT_OK


def cmd_recover(st, a) -> int:
    moved = st.recover_expired(actor="job.py")
    _print({"contract": CONTRACT, "moved": [{"job_id": j, "state": s} for j, s in moved]}, True)
    return EXIT_OK


def _remote_ops_factory():
    """The real transport (direct ssh to CPP_REMOTE_HOST, default gex44). Tests replace this function."""
    from modules.durable_job.adapters.remote import RemoteConfig, SshOps
    return SshOps(RemoteConfig.from_env())


def _run_remote(st, a) -> int:
    """W5: run the job on the remote host. Local RAM admission is skipped -- remote work uses none of the local
    RAM that cap protects -- and the output says so."""
    from modules.durable_job.adapters import ADAPTERS
    ops = _remote_ops_factory()
    adapter = ADAPTERS["remote"](db=st.path, ops=ops, config=ops.config)
    state, detail = adapter.start(a.job_id)
    if state == "RUNNING":
        state, detail = adapter.wait(a.job_id)
    _print({"contract": CONTRACT, "job_id": a.job_id, "state": state, "result_id": detail.get("result_id"),
            "admission": "skipped: remote", "adapter": "remote", "detail": detail}, a.json)
    return EXIT_OK if state == SUCCEEDED else EXIT_JOB_FAILED


def cmd_run(st, a) -> int:
    job = st.get(a.job_id)
    if job is None:
        print(f"no job {a.job_id}", file=sys.stderr)
        return EXIT_REFUSED
    argv = job["payload"].get("argv") or []
    if not argv:
        print(f"job {a.job_id} has no command", file=sys.stderr)
        return EXIT_REFUSED
    if getattr(a, "adapter", "inline") == "remote":
        return _run_remote(st, a)
    if _REFUSE_REMOTE_WORKER_INLINE and admission.is_remote_worker(a.worker):
        # 06-VERIFICATION W1: admission never counts a remote: worker as a local slot, so an inline run under that
        # name would escape the local cap. The caller's full worker string is not echoed.
        msg = (f"REFUSED inline run: a worker named {admission.REMOTE_WORKER_PREFIX}... is skipped by local admission"
               " (it never holds a local slot), so it cannot run on this host; use --adapter remote for remote work")
        print(msg, file=sys.stderr)
        if getattr(a, "json", False):
            _print(contract.error_view("refused", msg), True)
        return EXIT_REFUSED
    if job["state"] == QUEUED:
        adm = admission.admit(st, job_ids=[a.job_id], actor="job.py")
        if st.get(a.job_id)["state"] != ADMITTED:
            verdict = adm["refused"][0]["verdict"] if adm["refused"] else "CAP_FULL"
            print(f"REFUSED admission {verdict}: cap {adm['cap']} busy {adm['busy']}"
                  f" available_mb {adm['available_mb']} floor_mb {adm['floor_mb']} cpu_count {adm['cpu_count']};"
                  f" job stays QUEUED. {admission.ESCAPE_HINT}", file=sys.stderr)
            return EXIT_REFUSED
    lease = a.lease or max(60.0, (job["timeout_s"] or 0) * 2)
    fence = st.claim(a.job_id, a.worker, lease_s=lease)
    proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **procident.popen_group_kwargs())
    ident = procident.identify(proc.pid)
    st.record_process(a.job_id, fence, pid=proc.pid, proc_created=ident.created if ident else None,
                      cmdline_sha256=ident.cmdline_sha256 if ident else None)
    rss = procident.PeakRss.begin(ident)  # W6 D5: daemon sampler; the timeout/kill path below is unchanged
    try:
        out, err = proc.communicate(timeout=job["timeout_s"])
    except subprocess.TimeoutExpired:
        killed = procident.kill_tree(ident) if ident else {"killed": False, "reason": "identity unknown"}
        if not killed.get("killed"):
            proc.kill()
        proc.communicate()
        peak = rss.stop()
        st.record_peak_rss(a.job_id, fence, peak)  # before the terminal: the attempt must still hold the job
        state = st.timeout(a.job_id, fence, reason=f"timeout after {job['timeout_s']}s; {killed.get('reason')}")
        _print({"contract": CONTRACT, "job_id": a.job_id, "state": state, "kill": killed, "peak_rss_mb": peak},
               a.json)
        return EXIT_JOB_FAILED
    peak = rss.stop()
    st.record_peak_rss(a.job_id, fence, peak)
    manifest = {"argv": argv, "returncode": proc.returncode, "stderr_tail": err[-2000:].decode("utf-8", "replace"),
                "verified": False, "process": ident.to_dict() if ident else None}
    rid = st.put_result(a.job_id, fence, out, manifest=manifest)
    target = SUCCEEDED if proc.returncode == 0 else FAILED
    st.finish(a.job_id, fence, target, reason=f"exit {proc.returncode}")
    _print({"contract": CONTRACT, "job_id": a.job_id, "state": target, "result_id": rid,
            "returncode": proc.returncode, "peak_rss_mb": peak}, a.json)
    return EXIT_OK if target == SUCCEEDED else EXIT_JOB_FAILED


def cmd_admit(st, a) -> int:
    _print({"contract": CONTRACT, **admission.admit(st, actor="job.py")}, True)
    return EXIT_OK


def cmd_route(st, a) -> int:
    """W4 router: which modality this command should run in, and the rule that decided it.
    The open store supplies measured history (A3); the raw command is never echoed back."""
    argv = list(a.cmd or [])
    if argv and argv[0] == "--":
        argv = argv[1:]
    route = router.decide(argv, cls=a.route_class, job_class=a.job_class, has_dependents=a.has_dependents,
                          outlive_session=a.outlive_session, store=st)
    _print({"contract": CONTRACT, **route.to_dict()}, a.json)
    return EXIT_OK


def cmd_priors(st, a) -> int:
    """W6 learned priors: build a new version from transcripts + store attempts, show, eval (held-out recompute,
    --report writes the scrubbed uaef.priors.heldout/1 JSON), rollback to the previously active version."""
    if a.action == "build":
        from datetime import datetime, timedelta, timezone
        from tools import transcript_events
        since = datetime.now(timezone.utc) - timedelta(days=a.since_days)
        base = Path(a.projects_dir) if a.projects_dir else transcript_events.DEFAULT_PROJ_BASE
        files = transcript_events.select_files(base, a.project, since)
        out = priors.build(st, files=files, since=since, window_days=a.since_days)
    elif a.action == "show":
        out = priors.show(st, a.version)
    elif a.action == "eval":
        if a.report:
            rep = priors.build_report(st, a.version)
            priors.write_report(a.report, rep)
            out = {"version": rep["version"], "reproduced": rep["reproduced"], "overall": rep["overall"],
                   "better_classes": rep["better_classes"], "report_written": True}
        else:
            out = priors.evaluate_version(st, a.version)
    else:
        out = priors.rollback(st)
    _print({"contract": CONTRACT, "action": a.action, **out}, a.json)
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="job.py", description=__doc__.split("\n\n")[0])
    p.add_argument("--db", default=None)
    sub = p.add_subparsers(dest="verb", required=True)
    e = sub.add_parser("enqueue")
    e.add_argument("--mission", required=True)
    e.add_argument("--kind", required=True)
    e.add_argument("--key", required=True)
    e.add_argument("--input-version", required=True)
    e.add_argument("--class", dest="job_class", default=PURE, choices=JOB_CLASSES)
    e.add_argument("--timeout", type=float, default=None)
    e.add_argument("--depends-on", dest="depends_on", nargs="+", default=[], metavar="ID")
    e.add_argument("--json", action="store_true")
    e.add_argument("cmd", nargs=argparse.REMAINDER)
    for name in ("status", "results"):
        s = sub.add_parser(name)
        s.add_argument("job_id")
        s.add_argument("--json", action="store_true")
    ls = sub.add_parser("list")
    ls.add_argument("--mission")
    ls.add_argument("--state", nargs="*")
    ls.add_argument("--json", action="store_true")
    c = sub.add_parser("cancel")
    c.add_argument("job_id")
    c.add_argument("--reason")
    c.add_argument("--json", action="store_true")
    r = sub.add_parser("run")
    r.add_argument("job_id")
    r.add_argument("--adapter", choices=("inline", "remote"), default="inline",
                   help="inline: run here under W4 admission (default); remote: run on CPP_REMOTE_HOST over ssh")
    r.add_argument("--worker", default="job.py")
    r.add_argument("--lease", type=float, default=None)
    r.add_argument("--json", action="store_true")
    k = sub.add_parser("ack")
    k.add_argument("result_id")
    k.add_argument("--consumer", required=True)
    k.add_argument("--kind", required=True, choices=("delivered", "consumed"))
    k.add_argument("--json", action="store_true")
    sub.add_parser("recover")
    ad = sub.add_parser("admit")
    ad.add_argument("--json", action="store_true")
    rt = sub.add_parser("route")
    rt.add_argument("--class", dest="job_class", default=PURE, choices=JOB_CLASSES)
    rt.add_argument("--route-class", dest="route_class", default=None,
                    help="override the command class instead of classifying the command text")
    rt.add_argument("--has-dependents", action="store_true")
    rt.add_argument("--outlive-session", action="store_true")
    rt.add_argument("--json", action="store_true")
    rt.add_argument("cmd", nargs=argparse.REMAINDER)
    pr = sub.add_parser("priors", help="W6 learned priors: build | show | eval | rollback (CPP_DURABLE_JOB_PRIORS=off"
                                       " makes the router ignore them)")
    pr.add_argument("action", choices=("build", "show", "eval", "rollback"))
    pr.add_argument("--json", action="store_true")
    pr.add_argument("--projects-dir", dest="projects_dir", default=None,
                    help="transcript store root (default ~/.claude/projects)")
    pr.add_argument("--project", default=None, help="one project dir name under --projects-dir (default: all)")
    pr.add_argument("--since-days", dest="since_days", type=float, default=priors.DEFAULT_SINCE_DAYS)
    pr.add_argument("--version", type=int, default=None)
    pr.add_argument("--report", default=None, help="eval only: write the scrubbed held-out JSON report here")
    return p


VERBS = {"enqueue": cmd_enqueue, "status": cmd_status, "list": cmd_list, "cancel": cmd_cancel,
         "run": cmd_run, "results": cmd_results, "ack": cmd_ack, "recover": cmd_recover, "route": cmd_route,
         "admit": cmd_admit, "priors": cmd_priors}


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    try:
        with DurableJobStore(a.db) as st:
            return VERBS[a.verb](st, a)
    except DurableJobError as exc:
        print(f"REFUSED {exc.__class__.__name__}: {exc}", file=sys.stderr)
        if getattr(a, "json", False):  # `recover` has no --json flag
            _print(contract.error_view("refused", f"{exc.__class__.__name__}: {exc}"), True)
        return EXIT_REFUSED


if __name__ == "__main__":
    sys.exit(main())
