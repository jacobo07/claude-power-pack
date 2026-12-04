#!/usr/bin/env python3
"""Measure, rebuild and replay motion (Phase 5, plan 05-03). Run the Playwright commands through the shim:
    python3 tools/uwre_pw_shim.py tools/uwre_motion.py measure RUN_ID (--dir DIR | --url URL) [--method-change TEXT]
    python3 tools/uwre_pw_shim.py tools/uwre_motion.py measure-scroll RUN_ID [--dir DIR] [--page villa.html] [--method-change TEXT]
    python3 tools/uwre_pw_shim.py tools/uwre_motion.py replay-scroll RUN_ID --dir REBUILD_DIR [--method-change TEXT] [--engine native|gsap]
    python3 tools/uwre_pw_shim.py tools/uwre_motion.py build   RUN_ID OUT_DIR [--engine native|gsap]
    python3 tools/uwre_pw_shim.py tools/uwre_motion.py replay  RUN_ID --dir REBUILD_DIR [--method-change TEXT]
    python3 -I tools/uwre_motion.py --check-exit RC [--results PATH]
    python3 -I tools/uwre_motion.py --outcome UWRE-12 [--results PATH] --expect-exit RC
measure: A/A noise of the sampler on the original, measured rows merged into the run DNA, everything written to motion-results.json.
build: rebuild the run with its measured motion rows emitted (the static rebuild is unchanged when no row has timing).
replay: sample the rebuilt page, compare it with the original, store the replay error and an attempt per row.
--check-exit RC: exit 0 when RC is 0, or RC is 3 and every BLOCKED gate carries a code from the closed list; else 1.
--outcome: classify the recorded results (O1..O5 or UNCLASSIFIED); prints `CLASS STATUS`, exits 0 on a class, 1 on UNCLASSIFIED.
Exit codes: 0 ok, 1 failure."""
import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from modules.uwre import dna as D, motion as M, store  # noqa: E402

DATA = Path(os.path.expanduser("~/missions/uwre-data"))
FIXTURE = DATA / "gp1" / "Inmobiliaria Lujo Template #1"
N_CONSTRUCT, N_HOLDOUT, N_REPLAY = 3, 5, 4
N_SCROLL_HOLD, N_SCROLL_REPLAY, N_LAG = 3, 2, 3


def _serve_dir(directory):
    from modules.uwre import judge as J
    srv, port = J.serve(directory)
    return srv, "http://127.0.0.1:%d" % port


def check_exit(rc: int, results) -> int:
    if rc == 0:
        return 0
    if rc != 3:
        return 1
    gates = (results or {}).get("gates", {})
    blocked = [g for g in gates.values() if g.get("result") == "BLOCKED"]
    if not blocked:
        return 1
    return 0 if all(g.get("code") in M.CLOSED_CODES for g in blocked) and not any(g.get("result") == "FAIL" for g in gates.values()) else 1


def cmd_measure(a):
    from playwright.sync_api import sync_playwright
    run = store.Run.open(a.run_id, a.root)
    res = M.load_results(a.results)
    if a.method_change:
        res["noise"]["method_changes"].append({"n": len(res["noise"]["method_changes"]) + 1, "text": a.method_change})
    srv = None
    url = a.url
    if a.dir:
        srv, base = _serve_dir(a.dir)
        url = base + "/index.html"
    elif url:
        from modules.uwre import acquire_dna as AD
        rights = (run.load_dna().get("source") or {}).get("rights") or {}
        try:  # same pre-fetch gate as acquire: http(s) only, robots.txt unless the run is declared owned
            AD.fetch_gate(url, (rights.get("allowed_use") or {}).get("value"))
        except (AD.RobotsRefusal, ValueError) as e:
            print("REFUSED: %s" % e)
            return 4
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            try:
                raws = M.sample_many(br, url, N_CONSTRUCT + N_HOLDOUT)
            finally:
                br.close()
    finally:
        if srv:
            srv.shutdown()
    rows = M.construct_rows(raws[:N_CONSTRUCT])
    aa = M.aa_noise(raws[N_CONSTRUCT:], rows)
    res["noise"].update({"aa_rmse": aa["max"], "aa_mean": aa["mean"], "aa_per_row": aa["per_row"], "aa_pairs_used": aa["pairs_used"],
                         "rows_constructed": len(rows), "rows_resolved": aa["rows_compared"], "threshold": M.BOUND,
                         "construct_runs": N_CONSTRUCT, "holdout_runs": N_HOLDOUT, "frames_per_run": [len(r["frames"]) for r in raws],
                         "statistic": "per row the median replay error over pairs of independent holdout runs (pairs with a frame gap above %g ms inside the window "
                                      "are not used, a row needs %d usable pairs); the figure is the maximum over rows" % (M.GAP_MS, M.MIN_PAIRS)})
    # evidence: every raw sampling, content-addressed
    tmp = Path(tempfile.mkdtemp(prefix="uwre-mo-"))
    f = tmp / "load-samples.json"
    f.write_text(json.dumps({"viewport": [M.WIDTH, M.HEIGHT], "stamp": M.STAMP, "construct": N_CONSTRUCT, "holdout": N_HOLDOUT, "runs": raws}), encoding="utf-8")
    dna = run.load_dna()
    ev_rec = run.put_asset(f, "measurement", "uwre.motion", "1")
    ev_id = "e_motion_samples"
    dna["evidence"][ev_id] = ev_rec
    from modules.uwre import motion_emit
    # tree ordinal -> acquisition qi, from the base DOM evidence
    w = 1280 if "e_dom_1280" in dna["evidence"] else int(sorted(k for k in dna["evidence"] if k.startswith("e_dom_"))[-1].split("_")[-1])
    qi_map = M.qi_of_ordinals(json.loads((run.dir / dna["evidence"]["e_dom_%d" % w]["path"]).read_text(encoding="utf-8")))
    keep, dropped = [], []
    for r in rows:
        k = "%d_%s" % (r["ord"], r["property"])
        rid = "l%d_%s" % (qi_map[r["ord"]], r["property"])
        entry = {"trigger": "load", "run": a.run_id, "ord": r["ord"], "qi": qi_map[r["ord"]], "property": r["property"], "row": r,
                 "attempts": [], "replay_error": None, "aa_error": aa["per_row"].get(k)}
        if aa["per_row"].get(k) is None:
            entry.update(unmeasured=True, reason_code="SPARSE_SAMPLING", reason="fewer than %d usable A/A pairs: frame gaps above %g ms in the window" % (M.MIN_PAIRS, M.GAP_MS))
            dropped.append(rid)
        else:
            keep.append(r)
        res["rows"][rid] = entry
    facts = M.dna_rows(keep, qi_map, ev_id)
    for k in list(dna["motion"]):  # a re-measure replaces the load rows it measured before
        if k.startswith("l") and (dna["motion"][k].get("trigger", {}).get("value") == "load"):
            del dna["motion"][k]
    dna["motion"].update(facts)
    for pr in dna.setdefault("provenance", {}).setdefault("produced_by", []):  # a provenance row left with an empty time: restore it from the ledger
        if isinstance(pr, dict) and not pr.get("at"):
            at = next((e["at"] for e in run.events() if e.get("stage") == pr.get("stage") and e.get("event") == "done"), None)
            if at:
                pr["at"] = at
                res.setdefault("dna_repairs", []).append({"stage": pr["stage"], "field": "at", "restored_from": "ledger done event", "value": at})
    dna["provenance"]["produced_by"].append({"stage": "motion", "tool": "uwre.motion", "version": "1", "at": store._now()})
    v = D.validate(dna)
    if not v["ok"]:
        print("MEASURE-FAILED: DNA validator rejected the rows: %s" % (v["errors"][:5],))
        return 1
    run.save_dna(dna)
    M.save_results(res, a.results)
    print(json.dumps({"rows_measured": len(keep), "rows_unresolved": dropped, "aa_rmse_max": aa["max"], "aa_mean": aa["mean"],
                      "method": res["noise"]["method"], "method_changes": len(res["noise"]["method_changes"]), "per_row": aa["per_row"]}, indent=1))
    return 0


def cmd_replay(a):
    from playwright.sync_api import sync_playwright
    run = store.Run.open(a.run_id, a.root)
    res = M.load_results(a.results)
    dna = run.load_dna()
    held = json.loads((run.dir / dna["evidence"]["e_motion_samples"]["path"]).read_text(encoding="utf-8"))
    hold = held["runs"][held["construct"]:]
    srv, base = _serve_dir(a.dir)
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            try:
                reb = M.sample_many(br, base + "/index.html", N_REPLAY)
            finally:
                br.close()
    finally:
        srv.shutdown()
    method = a.method_change or "native Web Animations replay of the measured row"
    rows = [e["row"] for e in res["rows"].values() if e["run"] == a.run_id and e["trigger"] == "load" and not e.get("unmeasured")]
    errs = M.summarise(M.pair_errors(reb, hold, rows))
    for rid, e in res["rows"].items():
        if e["run"] != a.run_id or e["trigger"] != "load" or e.get("unmeasured"):
            continue
        k = "%d_%s" % (e["ord"], e["property"])
        err = errs["per_row"].get(k)
        e["replay_error"] = err
        e["replay_pairs_used"] = errs["pairs_used"][k]
        e["attempts"].append({"method": method, "engine": a.engine, "error": err, "dir": os.path.basename(os.path.normpath(a.dir))})
        if err is None:
            e["unmeasured"] = True
            e["reason_code"] = "SPARSE_SAMPLING"
    M.save_results(res, a.results)
    print(json.dumps({"replay": errs["per_row"], "pairs_used": errs["pairs_used"], "max": errs["max"], "mean": errs["mean"]}, indent=1))
    return 0


def _scroll_ctx(a):
    """Shared set-up of the scroll commands: run, DNA, tracked rows, 1280 tree."""
    run = store.Run.open(a.run_id, a.root)
    dna = run.load_dna()
    w = 1280 if "e_dom_1280" in dna["evidence"] else int(sorted(k for k in dna["evidence"] if k.startswith("e_dom_"))[-1].split("_")[-1])
    tree = json.loads((run.dir / dna["evidence"]["e_dom_%d" % w]["path"]).read_text(encoding="utf-8"))
    return run, dna, M.scroll_meta(dna, tree)


def _tol_px(run):
    return json.loads((run.dir / "judge-freeze.json").read_text(encoding="utf-8"))["thresholds"]["tol_px"]


def cmd_measure_scroll(a):
    from playwright.sync_api import sync_playwright
    run, dna, meta = _scroll_ctx(a)
    res = M.load_results(a.results)
    sn = res.setdefault("scroll_noise", {"method": 1, "method_changes": [], "aa_rmse": None, "threshold": M.BOUND})
    if a.method_change:
        sn["method_changes"].append({"n": len(sn["method_changes"]) + 1, "text": a.method_change})
    srv, base = _serve_dir(a.dir or FIXTURE)
    url = base + "/" + a.page
    t0 = time.time()
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            try:
                c1 = M.sample_scroll(br, url, meta)
                pos = [s["pos"] for s in c1["steps"]]
                c2 = M.sample_scroll(br, url, meta, positions=pos)
                mx = c1["max"]
                hpos = [int(round((i + 0.5) * mx / M.SCROLL_STEPS)) for i in range(M.SCROLL_STEPS)]
                hold = [M.sample_scroll(br, url, meta, positions=hpos) for _ in range(N_SCROLL_HOLD)]
                rows = M.build_scroll_rows(c1, c2, meta, _tol_px(run))
                for r in rows:
                    r["_j"] = next(i for i, m in enumerate(meta) if m["row_id"] == r["row_id"])
                good = [r for r in rows if not r.get("unmeasured")]
                lagpos = mx // 2
                lags = [M.sample_lag(br, url, meta, lagpos) for _ in range(N_LAG)]
            finally:
                br.close()
    finally:
        srv.shutdown()
    aa = M.scroll_summary(M.scroll_pairs(hold, hold, good, same=True))
    lag = M.lag_rows(lags, good)
    sn.update({"aa_rmse": aa["max"], "aa_mean": aa["mean"], "aa_per_row": aa["per_row"], "rows_resolved": aa["rows_compared"],
               "threshold": M.BOUND, "holdout_runs": N_SCROLL_HOLD, "steps": M.SCROLL_STEPS, "max_scroll_px": mx, "page": a.page,
               "repeat_noise_max": round(max(r["noise"] for r in good), 5) if good else None,
               "settle_cap_ms": M.SETTLE_CAP_MS, "capped_steps": sum(1 for s in c1["steps"] if s["capped"]),
               "elapsed_s": round(time.time() - t0, 1),
               "statistic": "per row the median RMSE of settled progress over pairs of independent holdout sweeps at positions half a step off the construction grid, "
                            "taken inside the row's active scroll range; the figure is the maximum over rows"})
    sn["lag"] = {"jump_to_px": lagpos, "repeats": N_LAG, "cap_ms": M.LAG_CAP_MS, "min_delta": M.LAG_MIN_DELTA, "rows_with_lag": sum(1 for v in lag.values() if v["lag_ms"] is not None)}
    sn["holdout_positions"] = hpos
    tmp = Path(tempfile.mkdtemp(prefix="uwre-ms-"))
    f = tmp / "scroll-samples.json"
    f.write_text(json.dumps({"viewport": [M.WIDTH, M.HEIGHT], "page": a.page, "construct": [c1, c2], "holdout": hold, "lag": lags, "rows_meta": meta}), encoding="utf-8")
    g = tmp / "scroll-rows.json"
    clean = {r["row_id"]: {k: v for k, v in r.items() if k != "_j"} for r in rows}
    for k, v in lag.items():
        clean[k]["lag"] = v
    g.write_text(json.dumps({"viewport": [M.WIDTH, M.HEIGHT], "page": a.page, "max_scroll_px": mx, "rows": clean}, sort_keys=True), encoding="utf-8")
    dna["evidence"]["e_motion_scroll"] = run.put_asset(f, "measurement", "uwre.motion", "1")
    dna["evidence"]["e_motion_scroll_rows"] = run.put_asset(g, "measurement", "uwre.motion", "1")
    done = M.apply_scroll_dna(dna, good, "e_motion_scroll", "e_motion_scroll_rows")
    dna["provenance"]["produced_by"].append({"stage": "motion-scroll", "tool": "uwre.motion", "version": "1", "at": store._now()})
    v = D.validate(dna)
    if not v["ok"]:
        print("MEASURE-SCROLL-FAILED: DNA validator rejected the rows: %s" % (v["errors"][:5],))
        return 1
    run.save_dna(dna)
    for r in rows:
        e = {"trigger": "scroll", "run": a.run_id, "ord": r["ord"], "qi": r["qi"], "property": r["property"], "row": {k: v for k, v in r.items() if k != "_j"},
             "attempts": [], "replay_error": None, "aa_error": aa["per_row"].get(r["row_id"])}
        if r.get("unmeasured"):
            e.update(unmeasured=True, reason_code=r["reason_code"], reason=r["reason"])
        elif r.get("pin"):
            e["pinned"] = True
        if not r.get("unmeasured"):
            e["lag"] = lag[r["row_id"]]
        res["rows"][r["row_id"]] = e
    M.save_results(res, a.results)
    print(json.dumps({"rows": len(rows), "measured": len(good), "unmeasured": [(r["row_id"], r["reason_code"]) for r in rows if r.get("unmeasured")],
                      "pinned": [r["row_id"] for r in good if r.get("pin")], "aa_rmse_max": aa["max"], "aa_mean": aa["mean"],
                      "repeat_noise_max": sn["repeat_noise_max"], "max_scroll_px": mx, "rows_with_lag": sn["lag"]["rows_with_lag"],
                      "elapsed_s": sn["elapsed_s"]}, indent=1))
    return 0


def cmd_replay_scroll(a):
    from playwright.sync_api import sync_playwright
    run, dna, meta = _scroll_ctx(a)
    res = M.load_results(a.results)
    held = json.loads((run.dir / dna["evidence"]["e_motion_scroll"]["path"]).read_text(encoding="utf-8"))
    hold = held["holdout"]
    rows_doc = json.loads((run.dir / dna["evidence"]["e_motion_scroll_rows"]["path"]).read_text(encoding="utf-8"))["rows"]
    report = json.loads((Path(a.dir) / "rebuild-report.json").read_text(encoding="utf-8"))
    mo = report.get("motion") or {}
    emitted = set(mo.get("emitted_scroll", []))
    hpos = res["scroll_noise"]["holdout_positions"]
    srv, base = _serve_dir(a.dir)
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            try:
                reb = [M.sample_scroll(br, base + "/index.html", meta, positions=hpos) for _ in range(N_SCROLL_REPLAY)]
            finally:
                br.close()
    finally:
        srv.shutdown()
    method = a.method_change or "native CSS scroll-driven timeline, keyframes sampled from the measured settled curve"
    rows = []
    for i, m in enumerate(meta):
        r = rows_doc.get(m["row_id"])
        if r and not r.get("unmeasured"):
            rows.append({**r, "_j": i})
    todo = [r for r in rows if r["row_id"] in emitted]
    errs = M.scroll_summary(M.scroll_pairs(reb, hold, todo))
    for r in rows:
        e = res["rows"][r["row_id"]]
        if r["row_id"] in emitted:
            err = errs["per_row"][r["row_id"]]
            e["replay_error"] = err
            e["replay_pairs_used"] = errs["pairs_used"][r["row_id"]]
            e["attempts"].append({"method": method, "engine": a.engine, "error": err, "dir": os.path.basename(os.path.normpath(a.dir))})
            e.pop("unsupported_native", None)
        else:
            e["unsupported_native"] = True
            e["unsupported_reason"] = next((x["reason"] for x in mo.get("listed", []) if x["row"] == r["row_id"]), "not emitted by the native engine")
    res["scroll_replay"] = {"rows_in": len(rows), "rows_emitted": len(todo), "rows_listed": len(rows) - len(todo), "dir": os.path.basename(os.path.normpath(a.dir)),
                            "lag_not_reproduced": mo.get("lag_not_reproduced", []), "scripts": mo.get("scripts", []), "engine": a.engine}
    res["scroll_noise"]["replay_summary"] = {k: v for k, v in errs.items() if k != "per_row"}
    M.save_results(res, a.results)
    print(json.dumps({"replay": errs["per_row"], "max": errs["max"], "mean": errs["mean"], "emitted": len(todo), "listed": len(rows) - len(todo)}, indent=1))
    return 0


def cmd_build(a):
    from modules.uwre import rebuild as R
    run = store.Run.open(a.run_id, a.root)
    opts = {"scroll_step_rows": a.step_rows.split(",")} if a.step_rows else None
    out = R.rebuild(run, a.out_dir, motion_engine=a.engine, motion_options=opts)
    print(json.dumps({"out_dir": a.out_dir, "motion": out.get("motion")}, indent=1))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="uwre_motion", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check-exit", type=int, metavar="RC")
    p.add_argument("--outcome", metavar="UWRE-12")
    p.add_argument("--expect-exit", type=int)
    p.add_argument("--results")
    sub = p.add_subparsers(dest="cmd")
    m = sub.add_parser("measure"); m.add_argument("run_id"); m.add_argument("--dir"); m.add_argument("--url")
    m.add_argument("--method-change"); m.add_argument("--root"); m.add_argument("--results", dest="results")
    b = sub.add_parser("build"); b.add_argument("run_id"); b.add_argument("out_dir"); b.add_argument("--engine", default="native", choices=("native", "gsap")); b.add_argument("--root"); b.add_argument("--step-rows", help="comma list of scroll row ids emitted as a step (second method)")
    ms = sub.add_parser("measure-scroll"); ms.add_argument("run_id"); ms.add_argument("--dir"); ms.add_argument("--page", default="villa.html")
    ms.add_argument("--method-change"); ms.add_argument("--root"); ms.add_argument("--results", dest="results")
    rs = sub.add_parser("replay-scroll"); rs.add_argument("run_id"); rs.add_argument("--dir", required=True); rs.add_argument("--method-change")
    rs.add_argument("--engine", default="native"); rs.add_argument("--root"); rs.add_argument("--results", dest="results")
    r = sub.add_parser("replay"); r.add_argument("run_id"); r.add_argument("--dir", required=True); r.add_argument("--method-change")
    r.add_argument("--engine", default="native"); r.add_argument("--root"); r.add_argument("--results", dest="results")
    a = p.parse_args(argv)
    if a.check_exit is not None:
        res = M.load_results(a.results) if (a.results or M.RESULTS.exists()) else None
        return check_exit(a.check_exit, res)
    if a.outcome:
        return M.outcome_cli(a.outcome, a.results, a.expect_exit)
    if a.cmd == "measure":
        if not (a.dir or a.url):
            a.dir = str(FIXTURE)
        return cmd_measure(a)
    if a.cmd == "measure-scroll":
        return cmd_measure_scroll(a)
    if a.cmd == "replay-scroll":
        return cmd_replay_scroll(a)
    if a.cmd == "build":
        return cmd_build(a)
    if a.cmd == "replay":
        return cmd_replay(a)
    p.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
