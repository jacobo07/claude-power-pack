"""Band judge (Phase 5, plan 05-01): the frozen Phase 4 judge scores a page by its mean, so one failing region can hide inside a
passing page. This judge scores every row band and every top-level section on its own and fails if ANY of them fails; there is
no weighting or averaging across bands or sections.

Thresholds are never defined here (UWRE-40): they are read at call time from the truth run's judge-freeze.json. `freeze()`
records the sha256 of this file, the sha256 of judge.py and the thresholds read, BEFORE the first candidate of a benchmark case;
`assert_frozen()` raises when the file is absent or any of the three differs. Captures and the difference definition are the
frozen judge's own (`judge.capture_candidate`, `judge.flat`, `judge.within`, `residual.band_profile` = `judge.pixel_mad` per row band).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import judge as J
from . import residual as R
from . import store

FREEZE_NAME = "bandjudge-freeze.json"
BAND_PX = 100
WRAPPER_SHARE = 0.9
KEYS = ("boxes_within_tol_min", "height_delta_px_max", "pixel_mad_max", "tol_px")


class BandJudgeNotFrozen(Exception):
    pass


def source_sha() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def read_thresholds(run_dir) -> dict:
    p = Path(run_dir) / J.FREEZE_NAME
    if not p.exists():
        raise BandJudgeNotFrozen("the frozen judge's %s is absent from the run; nothing to read thresholds from" % J.FREEZE_NAME)
    t = json.loads(p.read_text())["thresholds"]
    return {k: t[k] for k in KEYS}


def freeze(run_dir) -> dict:
    p = Path(run_dir) / FREEZE_NAME
    if p.exists():
        return json.loads(p.read_text())
    doc = {"band_judge_sha256": source_sha(), "judge_sha256": J.source_sha(), "thresholds": read_thresholds(run_dir), "band_px": BAND_PX}
    p.write_text(json.dumps(doc, indent=1))
    return doc


def assert_frozen(run_dir) -> dict:
    p = Path(run_dir) / FREEZE_NAME
    if not p.exists():
        raise BandJudgeNotFrozen("band judge was not frozen before the first candidate")
    doc = json.loads(p.read_text())
    if doc["band_judge_sha256"] != source_sha():
        raise BandJudgeNotFrozen("band judge source changed after it was frozen; refusing to score")
    if doc["judge_sha256"] != J.source_sha():
        raise BandJudgeNotFrozen("judge.py changed after the band judge was frozen; refusing to score")
    if doc["thresholds"] != read_thresholds(run_dir):
        raise BandJudgeNotFrozen("thresholds in judge-freeze.json changed after the band judge was frozen; refusing to score")
    return doc


def sections(tree):
    """Top-level sections of a truth DOM tree: children of body, descending once into a single wrapper holding >= 90% of the body
    height. Returns [(flat_start, flat_end_exclusive, node)] over the preorder flat list of the whole tree."""
    fl = J.flat(tree)
    kids = [i for i, x in enumerate(fl) if x["parent"] == 0]
    body_h = tree["rect"][3]
    if len(kids) == 1 and body_h > 0 and fl[kids[0]]["node"]["rect"][3] >= WRAPPER_SHARE * body_h:
        root = kids[0]
        kids = [i for i, x in enumerate(fl) if x["parent"] == root]
    size = [1] * len(fl)
    for i in range(len(fl) - 1, 0, -1):
        size[fl[i]["parent"]] += size[i]
    return [(i, i + size[i], fl[i]["node"]) for i in kids]


def score_captured(run_dir, truth_docs, shots, cand, ship, thresholds=None, band_px=BAND_PX) -> dict:
    """truth_docs {w: dom json}; shots {w: truth full png}; cand {w: (dom json, png)}. Pure scoring, no browser."""
    t = thresholds or read_thresholds(run_dir)
    failures, per = [], {}
    for w in sorted(cand):
        cdoc, cpng = cand[w]
        fo, fn = J.flat(truth_docs[w]["tree"]), J.flat(cdoc["tree"])
        row = {"bands": 0, "sections": 0}
        if ship:
            bands, _ = R.band_profile(shots[w], cpng, band_px)
            if bands is None:
                failures.append({"width": w, "kind": "band", "reason": "screenshot unreadable"})
            else:
                row["bands"] = len(bands)
                row["max_band_mad"] = round(max(b["mad"] for b in bands), 3)
                for b in bands:
                    if b["mad"] > t["pixel_mad_max"]:
                        failures.append({"width": w, "kind": "band", "rows": [b["y0"], b["y1"]], "value": round(b["mad"], 3),
                                         "limit": t["pixel_mad_max"]})
        else:
            row["bands"] = "not applicable: reference content withheld, no pixel metric"
        comparable = [x["node"]["tag"] for x in fo] == [x["node"]["tag"] for x in fn]
        secs = sections(truth_docs[w]["tree"])
        row["sections"] = len(secs)
        for a, b, node in secs:
            name = "%s#%d" % (node["tag"], a)
            if not comparable:
                failures.append({"width": w, "kind": "section", "node": name, "reason": "tag sequences differ; boxes not comparable"})
                continue
            m = sum(1 for i in range(a, b) if J.within(fo[i]["node"], fn[i]["node"], 0.0, t["tol_px"]))
            share = m / (b - a)
            hd = abs(node["rect"][3] - fn[a]["node"]["rect"][3])
            if share < t["boxes_within_tol_min"]:
                failures.append({"width": w, "kind": "section", "node": name, "rows": [round(node["rect"][1]), round(node["rect"][1] + node["rect"][3])],
                                 "value": round(share, 4), "limit": t["boxes_within_tol_min"], "metric": "boxes_within_tol"})
            if hd > t["height_delta_px_max"]:
                failures.append({"width": w, "kind": "section", "node": name, "value": round(hd, 2), "limit": t["height_delta_px_max"],
                                 "metric": "height_delta_px"})
        per[str(w)] = row
    return {"verdict": "FAIL" if failures or not per else "PASS", "failures": failures, "per_width": per, "thresholds_applied": t,
            "rule": "FAIL if any band or any section fails; no weighting or averaging"}


def score(run, out_dir, band_px=BAND_PX) -> dict:
    """Score a rebuild directory against the truth run. Raises BandJudgeNotFrozen unless the band judge was frozen first."""
    frozen = assert_frozen(run.dir)
    dna = run.load_dna()
    ev = dna["evidence"]
    ship = dna["source"]["rights"].get("allowed_use", {}).get("value") in J.OWNED_LIKE
    caps = J.capture_candidate(run, out_dir)
    truth = {w: json.loads((run.dir / ev["e_dom_%d" % w]["path"]).read_text()) for w in caps}
    shots = {w: run.dir / ev["e_shot_full_%d" % w]["path"] for w in caps}
    res = score_captured(run.dir, truth, shots, caps, ship, frozen["thresholds"], band_px)
    res["frozen"] = frozen
    res["ship"] = ship
    return res
