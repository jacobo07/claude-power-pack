#!/usr/bin/env python3
"""Screenshot mode (UWRE-10): full-page screenshots -> GEOMETRY-ONLY site, optionally scored against a truth run.
Run through the Playwright shim:
  python3 tools/uwre_pw_shim.py tools/uwre_shots.py --shots DIR --run-id ID --out OUT [--allowed-use owned] [--scale S]
        [--truth RUN_ID --result RESULT.json] [--scope site|component]
DIR holds one image per declared viewport width, named <width>.png (or .jpg): 375.png, 768.png, 1280.png, 1440.png.
--scope component takes ONE crop (--crop FILE.png): no section segmentation, emits OUT/component/ (fragment, scoped css, metadata).
Text is never recovered (no OCR on this host): every text line is a same-extent run of U+2588. Images ship as crops only for
owned, licensed or authorised_clone sources; otherwise they are labelled neutral boxes. The result is never a finished site.
--truth scores each width against the truth run (UWRE_RUNS) the engine never saw, next to a measured blank page of the same size.
Exit 0 ok, 1 refused (bad image, scale unknown, invalid), 2 usage."""
import argparse
import json
import os
import re
import sys
from pathlib import Path

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from modules.uwre import shots as S, store  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog="\n".join(__doc__.split("\n")[1:]))
    ap.add_argument("--shots", help="directory of <width>.png files")
    ap.add_argument("--crop", help="one component crop (with --scope component)")
    ap.add_argument("--run-id", default="shots-run")
    ap.add_argument("--root", default=None, help="store root for the NEW run (default UWRE_RUNS); the truth run is always read from UWRE_RUNS")
    ap.add_argument("--out", required=True)
    ap.add_argument("--allowed-use", default="unknown")
    ap.add_argument("--scale", type=float, default=None, help="explicit CSS scale; required when the declared width disagrees with the pixels")
    ap.add_argument("--scope", choices=("site", "component"), default="site")
    ap.add_argument("--truth", help="truth run id to score against")
    ap.add_argument("--result", help="write the per-width result JSON here")
    ap.add_argument("--widths", default="375,768,1280,1440", help="widths to report in the result (a width without a screenshot is INCONCLUSIVE)")
    a = ap.parse_args(argv)
    try:
        if a.scope == "component":
            if not a.crop:
                print("--scope component needs --crop FILE.png")
                return 2
            meta = S.component_from_crop(a.crop, a.out, a.allowed_use, a.scale or 1.0)
            print(json.dumps({"component": meta["component_class"], "text_not_recovered": meta["text_not_recovered"], "statement": meta["statement"]}))
            return 0
        if not a.shots:
            print("--shots DIR is required for --scope site")
            return 2
        files = {}
        for p in sorted(Path(a.shots).iterdir()):
            m = re.fullmatch(r"(\d{2,5})\.(png|jpe?g)", p.name, re.I)
            if m:
                files[int(m.group(1))] = p
        if not files:
            print("REFUSED: no <width>.png files in %s" % a.shots)
            return 1
        out = S.build(files, a.run_id, a.out, a.allowed_use, root=a.root, scale=a.scale)
    except (S.IngestRefused, S.ScaleUnknown) as e:
        print("REFUSED: %s" % e)
        return 1
    rep = out["report"]
    print(json.dumps({"counts": rep["counts"], "text_not_recovered": rep["text_not_recovered"], "images_withheld_for_rights": rep["images_withheld_for_rights"], "statement": rep["status"]}))
    if a.truth:
        truth = store.Run.open(a.truth)
        widths = [int(x) for x in a.widths.split(",")]
        scales = {w: pw["scale"] for w, pw in out["per_width"].items()}
        refs = {w: p for w, p in files.items()}
        res = S.score(truth, a.out, widths, out["run"], refs, scales)
        res["build"] = {"allowed_use": a.allowed_use, "source_sha256": rep["source_sha256"], "shots_dir": str(a.shots), "out_dir": str(a.out),
                        "counts": rep["counts"], "text_not_recovered": rep["text_not_recovered"], "text_withheld_for_rights": rep["text_withheld_for_rights"],
                        "images_withheld_for_rights": rep["images_withheld_for_rights"], "geometry_only": True, "statement": rep["status"],
                        "scale_decisions": rep["scale_decisions"], "truth_run": a.truth}
        if a.result:
            Path(a.result).write_text(json.dumps(res, indent=1), encoding="utf-8")
        for w, r in res["per_width"].items():
            print("%s: %s %s" % (w, r["status"], json.dumps({k: r.get(k) for k in ("candidate", "blank", "beats_blank", "below_threshold")})))
        return 0 if all(r["status"] != S.NOT_RECONSTRUCTION for r in res["per_width"].values()) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
