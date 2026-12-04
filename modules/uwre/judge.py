"""The frozen fidelity judge (Phase 4).

The judge compares a rebuilt site with the acquired original, per captured width: DOM boxes within TOL px, page-height delta
and (only when reference content is shipped) mean absolute pixel difference of full-page screenshots. Verdict thresholds live
in THRESHOLDS below. `freeze()` writes the thresholds and the sha256 of this file into the run BEFORE the first repair
candidate; `assert_frozen()` refuses to judge when either has changed, so the repair loop cannot move the goalposts.

Negative control: `negative_control()` shifts the rebuilt boxes 20 px; the judge must return FAIL on it, and PASS on a
perfect copy (positive control). A judge that cannot do both is blind and `selfcheck()` says so.

Thresholds were fixed with the Phase 3 baseline in view (docs: phases/04-self-healing-loop/EVIDENCE.md), and are frozen
before any Phase 4 candidate exists.
"""
from __future__ import annotations

import functools
import hashlib
import http.server
import json
import socket
import tempfile
import threading
from pathlib import Path

from . import acquire as A

TOL = 2.0
SHIFT = 20
THRESHOLDS = {"boxes_within_tol_min": 0.98, "height_delta_px_max": 4.0, "pixel_mad_max": 4.0, "tol_px": TOL}
OWNED_LIKE = ("owned", "licensed", "authorised_clone")
FREEZE_NAME = "judge-freeze.json"


class JudgeNotFrozen(Exception):
    pass


def source_sha() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def freeze(run_dir) -> dict:
    p = Path(run_dir) / FREEZE_NAME
    if p.exists():
        return json.loads(p.read_text())
    doc = {"thresholds": THRESHOLDS, "judge_sha256": source_sha()}
    p.write_text(json.dumps(doc, indent=1))
    return doc


def assert_frozen(run_dir) -> dict:
    p = Path(run_dir) / FREEZE_NAME
    if not p.exists():
        raise JudgeNotFrozen("judge was not frozen before the first candidate")
    doc = json.loads(p.read_text())
    if doc["thresholds"] != THRESHOLDS or doc["judge_sha256"] != source_sha():
        raise JudgeNotFrozen("judge changed after it was frozen (thresholds or source hash differ); refusing to judge")
    return doc


def flat(n, out=None, parent=-1):
    out = [] if out is None else out
    i = len(out)
    out.append({"node": n, "parent": parent})
    for k in n["kids"]:
        if isinstance(k, dict):
            flat(k, out, i)
    return out


def within(a, b, dy=0.0, tol=TOL):
    return all(abs(x - (y + (dy if i == 1 else 0))) <= tol for i, (x, y) in enumerate(zip(a["rect"], b["rect"])))


def serve(directory):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(directory))
    h.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


def run_widths(dna):
    return sorted(int(k.split("_")[-1]) for k in dna["evidence"] if k.startswith("e_dom_"))


def capture_candidate(run, out_dir, widths=None):
    """Capture the rebuilt site at the run's widths. Returns {w: (tree_json, full_screenshot_path)}. Needs Playwright."""
    from playwright.sync_api import sync_playwright
    dna = run.load_dna()
    srv, port = serve(out_dir)
    tmp = Path(tempfile.mkdtemp(prefix="uwre-judge-"))
    got = {}
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            try:
                for w in widths or run_widths(dna):
                    cap, _top, full, _ = A.capture_viewport(br, "http://127.0.0.1:%d/index.html" % port, w, tmp / ("s%d" % w), {}, 2500)
                    got[w] = (cap, full)
            finally:
                br.close()
    finally:
        srv.shutdown()
    return got


def compare(orig, cand, dy=0.0):
    """Per-node comparison of two captured DOM documents. `matched` is the list of node indices within TOL."""
    fo, fn = flat(orig["tree"]), flat(cand["tree"])
    r = {"page_height_original": orig["head"]["scrollH"], "page_height_candidate": cand["head"]["scrollH"],
         "nodes_original": len(fo), "nodes_candidate": len(fn)}
    r["height_delta_px"] = abs(r["page_height_original"] - r["page_height_candidate"])
    if [x["node"]["tag"] for x in fo] != [x["node"]["tag"] for x in fn]:
        r.update(boxes_within_tol=None, matched=[], note="tag sequences differ; box comparison not possible")
        return r
    m = [i for i, (a, b) in enumerate(zip(fo, fn)) if within(a["node"], b["node"], dy)]
    r.update(boxes_within_tol=round(len(m) / len(fo), 4), matched=m)
    return r


def pixel_mad(ref_png, new_png):
    import cv2
    import numpy as np
    ref, new = cv2.imread(str(ref_png)), cv2.imread(str(new_png))
    if ref is None or new is None:
        return None
    hh, ww = min(ref.shape[0], new.shape[0]), min(ref.shape[1], new.shape[1])
    return round(float(np.abs(ref[:hh, :ww].astype(np.int16) - new[:hh, :ww].astype(np.int16)).mean()), 3)


def verdict(per_width, ship=True, thresholds=None):
    """PASS only if every width meets every applicable threshold. Returns (bool, [reasons])."""
    t = thresholds or THRESHOLDS
    bad = []
    if not per_width:
        return False, ["no widths measured"]
    for w, r in sorted(per_width.items(), key=lambda kv: int(kv[0])):
        b = r.get("boxes_within_tol")
        if b is None:
            bad.append("%s: boxes not comparable" % w)
        elif b < t["boxes_within_tol_min"]:
            bad.append("%s: boxes_within_tol %.3f < %.2f" % (w, b, t["boxes_within_tol_min"]))
        if r.get("height_delta_px", 0) > t["height_delta_px_max"]:
            bad.append("%s: page height off by %.1f px" % (w, r["height_delta_px"]))
        if ship:
            m = r.get("pixel_mad")
            if m is None:
                bad.append("%s: pixel metric unavailable" % w)
            elif m > t["pixel_mad_max"]:
                bad.append("%s: pixel_mad %.2f > %.1f" % (w, m, t["pixel_mad_max"]))
    return (not bad), bad


def measure(run, out_dir):
    """Judge a rebuild directory against the run. Returns the full judgement (per width, verdict, frozen thresholds)."""
    frozen = assert_frozen(run.dir)
    dna = run.load_dna()
    ev = dna["evidence"]
    ship = dna["source"]["rights"].get("allowed_use", {}).get("value") in OWNED_LIKE
    per = {}
    for w, (cap, full) in capture_candidate(run, out_dir).items():
        orig = json.loads((run.dir / ev["e_dom_%d" % w]["path"]).read_text())
        r = compare(orig, cap)
        r["pixel_mad"] = pixel_mad(run.dir / ev["e_shot_full_%d" % w]["path"], full) if ship else None
        per[str(w)] = r
    ok, why = verdict(per, ship)
    return {"verdict": "PASS" if ok else "FAIL", "reasons": why, "ship": ship, "per_width": per, "frozen": frozen}


def negative_control(orig_docs, ship=True):
    """Synthetic controls on captured trees: a copy must PASS, the same copy shifted SHIFT px down must FAIL."""
    def per(dy):
        return {str(w): {**compare(d, d, dy), "pixel_mad": 0.0 if dy == 0 else 22.0} for w, d in orig_docs.items()}
    ok_copy, _ = verdict(per(0.0), ship)
    ok_shift, why = verdict(per(float(SHIFT)), ship)
    return {"copy_passes": ok_copy, "shifted_fails": not ok_shift, "shifted_reasons": why}


def selfcheck(orig_docs, ship=True):
    nc = negative_control(orig_docs, ship)
    nc["blind"] = not (nc["copy_passes"] and nc["shifted_fails"])
    return nc
