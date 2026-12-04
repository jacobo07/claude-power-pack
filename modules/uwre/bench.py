"""UWRE Phase 7 benchmark: run one fixture through acquire -> rebuild -> (heal | skip) and record measured cost.

Metrics come from what the run did, not from a claim: wall time per stage, heal rounds, unmatched boxes before/after,
owner interventions (ledger events whose stage is "owner"), and evidence-pool hits/misses (UWRE-31).
Two arms share ONE rebuild output (copied), so the only difference is whether the heal loop ran.
"""
import functools
import http.server
import json
import os
import shutil
import socket
import threading
import time
from pathlib import Path

from . import acquire_dna, heal as H, judge as J, rebuild as RB, store


def _serve(directory):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=directory)
    h.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


def ledger_counts(run):
    out = {"owner_interventions": 0, "pool_hit": 0, "pool_miss": 0}
    if run.ledger_path.exists():
        for line in run.ledger_path.read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("stage") == "owner":
                out["owner_interventions"] += 1
            if e.get("stage") == "pool":
                out["pool_hit" if e.get("event") == "hit" else "pool_miss"] += 1
    return out


def run_case(case_id, html_path, allowed_use, work, pool=None, arms=("heal", "skip"), max_rounds=5, settle_ms=800):
    """Acquire + rebuild once, then run each requested arm on a copy. Returns a metrics dict (also written to work/<case_id>.json)."""
    work = Path(work)
    runs = work / "runs"
    site = work / "site" / case_id
    site.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(html_path, site / "index.html")
    os.environ["UWRE_RUNS"] = str(runs)
    if pool:
        os.environ["UWRE_POOL"] = str(pool)
    else:
        os.environ.pop("UWRE_POOL", None)
    srv, port = _serve(str(site))
    url = "http://127.0.0.1:%d/index.html" % port
    res = {"case": case_id, "allowed_use": allowed_use, "arms": {}}
    try:
        t0 = time.time()
        run = store.Run.create(case_id, {"kind": "url", "ref": url}, str(runs))
        acquire_dna.acquire(url, run, allowed_use, "bench", settle_ms=settle_ms)
        res["acquire_s"] = round(time.time() - t0, 2)
    finally:
        srv.shutdown()
    run = store.Run.open(case_id, str(runs))
    base_out = work / "out" / case_id / "base"
    t0 = time.time()
    rb = RB.rebuild(run, str(base_out))
    res["rebuild_s"] = round(time.time() - t0, 2)
    res["geometry_only"] = bool(rb.get("geometry_only")) if isinstance(rb, dict) else None
    for arm in arms:
        out = work / "out" / case_id / arm
        if out.exists():
            shutil.rmtree(out)
        shutil.copytree(base_out, out)
        t0 = time.time()
        if arm == "heal":
            rep = H.heal(run, str(out), max_rounds)
        else:
            J.freeze(run.dir)
            base = H.independent_judge(run, str(out))
            rep = {"rounds_run": 0, "verdict_before": base["verdict"], "verdict_after": base["verdict"],
                   "unmatched_before": H._unmatched_total(base), "unmatched_after": H._unmatched_total(base),
                   "ship": base["ship"], "stop_reason": "skipped"}
        res["arms"][arm] = {"wall_s": round(time.time() - t0, 2), "rounds": rep["rounds_run"],
                            "verdict_before": rep["verdict_before"], "verdict_after": rep["verdict_after"],
                            "unmatched_before": rep["unmatched_before"], "unmatched_after": rep["unmatched_after"],
                            "stop_reason": rep["stop_reason"], "ship": rep["ship"]}
    res["ledger"] = ledger_counts(run)
    (work / (case_id + ".json")).write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res
