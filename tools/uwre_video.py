#!/usr/bin/env python3
"""UWRE video mode (UWRE-09). Run Playwright-bound subcommands through tools/uwre_pw_shim.py on this host.
  record OUT_DIR        record the owned fixture (route from the real 05-03 class) plus perspective, sway and crf30 variants
  probe FILE            ffprobe first, caps, decoded-frame count (rejects empty, truncated and non-video files)
  crop FILE OUT.png     find the filmed screen (quad) in the first rest frame and write the rectified frame
  run FILE --truth T --out DIR [--infer-mobile] [--truth-run ID]   stitch, build a geometry-only site, score, write video-1280.json
  score FILE --truth T --truth-run ID                              as run, printing the score only
  variants FILE --truth T [--out DIR]                              perspective and crf30 variants beside their own blank baselines -> video-variants.json
  --claim UWRE-09 --expect-exit RC [--results PATH] [--write]      derive the UWRE-09 status from stored VID gate results and the 05-03 class; --write updates done_status.json
  --check-exit RC       RC must equal the exit code video-gates.json implies (0 all pass, 3 closed BLOCKED only, 1 any FAIL)
Withheld text is U+2588 blocks, geometry-only (D-UWRE-FILLER)."""
import argparse
import json
import os
import sys
import time
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from modules.uwre import video as V, store  # noqa: E402

GATES_FILE = V.PHASE_DIR / "video-gates.json"
OUT_FILE = V.PHASE_DIR / "video-1280.json"


def implied_exit(doc):
    g = (doc or {}).get("gates") or {}
    if not g:
        return 1
    if any(v.get("result") not in ("PASS", "BLOCKED") for v in g.values()):
        return 1
    bl = [v for v in g.values() if v.get("result") == "BLOCKED"]
    if any(v.get("code") not in V.BLOCKED_CODES for v in bl):
        return 1
    return 3 if bl else 0


def _clean(d):
    return {k: v for k, v in d.items() if not k.startswith("_")}


def _run(a, write):
    truth = json.loads(Path(a.truth).read_text(encoding="utf-8"))
    root = Path(os.environ.get("UWRE_RUNS", os.path.expanduser("~/missions/uwre-data/runs")))
    tr = store.Run.open(a.truth_run, root)
    an = V.analyze_video(a.file, truth)
    res = V.video_to_site(a.file, truth, Path(a.out), "video-%s-%d" % (V.sha256_file(a.file)[:8], int(time.time())), truth_run=tr, root=root, analysis=an, allowed_use=a.allowed_use)
    doc = {"route": truth.get("route"), "motion_class": truth.get("motion_class"), "channels": {"camera": {"amplitude_px": an["camera_amplitude_px"], "quad_kind": an["quad_kind"]},
           "scroll": {"offsets": an["offsets"], "plateaus": an["plateaus"]}, "ui": "see V-UWRE-P5D-VID-09"}, "fixed": an["fixed"],
           "stitched_height": an["stitched_height"], "build": res["build"], "score": res.get("score"), "match_level": None}
    w = doc["score"]["per_width"][str(V.VIEW_W)]
    doc["blank_baseline"] = V.blank_numbers(w)
    w["claim_sentence"] = doc["claim_sentence"] = V.claim_sentence(w)
    doc["real_sample"] = V.real_sample()
    if a.infer_mobile:
        doc["mobile"] = V.infer_mobile(res["_boxes"], Path(a.out) / "mobile", tr)
    if write:
        OUT_FILE.write_text(json.dumps(doc, indent=1, default=str), encoding="utf-8")
    print(json.dumps(doc.get("score") if a.cmd == "score" else _clean(doc), indent=1, default=str)[:4000])
    return 0


def _claim(a):
    gdoc = json.loads(Path(a.results or GATES_FILE).read_text(encoding="utf-8"))
    cls = route = aa = err = None
    try:
        r = V.motion_route()
        cls, route, aa = r["class"], r["route"], r["aa_rmse"]
    except (V.PreconditionError, OSError, ValueError) as e:
        err = str(e)[:300]
    rd = lambda p: json.loads(Path(p).read_text(encoding="utf-8")) if Path(p).is_file() else None
    try:
        d = V.derive_claim(a.expect_exit, gdoc, rd(OUT_FILE), rd(V.VARIANTS_JSON), V.EVIDENCE_MD.read_text(encoding="utf-8") if V.EVIDENCE_MD.is_file() else "",
                           json.loads(V.DONE_STATUS.read_text(encoding="utf-8")), cls, route, aa=aa, cls_error=err)
    except V.Unclassified as e:
        print("UNCLASSIFIED %s" % e); return 1
    print("%s %s" % (d["status"], d["ui_motion_claim"]))
    if a.write:
        V.write_claim(V.claim_entry(d), key=a.claim)
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check-exit", type=int, default=None)
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("record").add_argument("out")
    sub.add_parser("probe").add_argument("file")
    c = sub.add_parser("crop"); c.add_argument("file"); c.add_argument("out")
    vp = sub.add_parser("variants"); vp.add_argument("file", help="directory holding plain.mp4 and the variants"); vp.add_argument("--truth", required=True)
    vp.add_argument("--truth-run", default="fx2"); vp.add_argument("--out", default="/tmp/uwre-video-variants")
    for n in ("run", "score"):
        p = sub.add_parser(n); p.add_argument("file"); p.add_argument("--truth", required=True); p.add_argument("--truth-run", default="fx2")
        p.add_argument("--out", default="/tmp/uwre-video-out"); p.add_argument("--infer-mobile", action="store_true")
        # Rights (review 2026-12-03): a screen recording of someone else's site is not owned by default. Pass
        # --allowed-use owned only for your own recording; anything else rebuilds geometry only.
        p.add_argument("--allowed-use", default="unknown",
                       choices=["owned", "licensed", "authorised_clone", "public_reference_study", "unknown"])
    ap.add_argument("--claim", default=None)
    ap.add_argument("--expect-exit", type=int, default=None)
    ap.add_argument("--results", default=None)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    if a.claim is not None:
        if a.claim != "UWRE-09" or a.expect_exit is None:
            print("--claim takes UWRE-09 and needs --expect-exit RC"); return 2
        return _claim(a)
    if a.check_exit is not None:
        try:
            doc = json.loads(GATES_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            print("CHECK-EXIT no readable %s: %s" % (GATES_FILE.name, e)); return 1
        want = implied_exit(doc)
        print("CHECK-EXIT given %d, video-gates.json implies %d" % (a.check_exit, want))
        return 0 if want == a.check_exit else 1
    try:
        if a.cmd == "probe":
            print(json.dumps(V.probe(a.file), indent=1, default=str)); return 0
        if a.cmd == "record":
            t = V.record(a.out); print(json.dumps({k: t[k] for k in ("motion_class", "route", "frames", "full_page_height")})); return 0
        if a.cmd == "crop":
            import cv2
            V.probe(a.file)
            cap = cv2.VideoCapture(a.file); cap.set(cv2.CAP_PROP_POS_FRAMES, 150); ok, f = cap.read(); cap.release()
            q = V.find_quad(f)
            out = V.rectify(f, q["quad"], (V.VIEW_W, V.VIEW_H)) if q["quad"] is not None else f
            cv2.imwrite(a.out, out); print("quad kind %s -> %s" % (q["kind"], a.out)); return 0
        if a.cmd == "variants":
            truth = json.loads(Path(a.truth).read_text(encoding="utf-8"))
            root = Path(os.environ.get("UWRE_RUNS", os.path.expanduser("~/missions/uwre-data/runs")))
            doc = V.variants_run(truth, a.file, store.Run.open(a.truth_run, root), root, Path(a.out) / "work", Path(a.out) / "sites")
            V.VARIANTS_JSON.write_text(json.dumps(doc, indent=1, default=str), encoding="utf-8")
            print(json.dumps({k: [v["beats_blank"], v["claim_sentence"]] for k, v in doc["variants"].items()}, indent=1)); return 0
        if a.cmd in ("run", "score"):
            return _run(a, a.cmd == "run")
    except (V.VideoRejected, V.PreconditionError) as e:
        print("REJECTED %s: %s" % (type(e).__name__, e)); return 2
    ap.print_help(); return 0


if __name__ == "__main__":
    sys.exit(main())
