#!/usr/bin/env python3
"""DOM-based single-component mode (UWRE-11): one element of an acquired run -> OUT/component/{fragment.html, component.css, component.json}.
  python3 tools/uwre_pw_shim.py tools/uwre_component.py --run RUN_ID --selector SEL --out OUT [--score] [--result FILE.json]
                                [--url URL --css-selector CSS]
SEL is tag, #id or tag#id with optional :nth(k) (classes are not captured by acquire, so they are refused). Every CSS selector in the output
is prefixed with a per-component class. Without rights (allowed_use not owned/licensed/authorised_clone) text becomes same-length U+2588 runs and
images labelled neutral boxes, and the result is stated geometry-only. --score renders the fragment at each aligned width and measures it against the
run's own capture next to a blank component. --url measures hover and focus in a live browser; states not measured stay listed unknown.
Exit 0 ok, 1 refused (bad selector, no DOM evidence, missing run), 2 usage."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from modules.uwre import component as C, store  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog="\n".join(__doc__.split("\n")[1:]))
    ap.add_argument("--run", required=True)
    ap.add_argument("--selector", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--score", action="store_true")
    ap.add_argument("--result")
    ap.add_argument("--url")
    ap.add_argument("--css-selector")
    a = ap.parse_args(argv)
    try:
        run = store.Run.open(a.run)
    except Exception as e:
        print("REFUSED: cannot open run %s: %s" % (a.run, e))
        return 1
    try:
        meta = C.extract(run, a.selector, a.out)
        if a.url:
            from modules.uwre import acquire_dna as AD
            try:  # same pre-fetch gate as acquire: http(s) only, robots.txt unless the run is declared owned
                AD.fetch_gate(a.url, meta["rights"]["allowed_use"])
            except (AD.RobotsRefusal, ValueError) as e:
                print("REFUSED: %s" % e)
                return 1
            meta = C.measure_states(meta, a.url, a.css_selector or a.selector, a.out)
        res = {"component": meta}
        if a.score:
            from modules.uwre import shots as S
            res["per_width"] = C.render_and_score(run, meta, a.out, Path(tempfile.mkdtemp(prefix="uwre-comp-")), S.blank_site)
    except C.ComponentRefused as e:
        print("REFUSED: %s" % e)
        return 1
    print(json.dumps({"component": meta["component_class"], "tag": meta["tag"], "nodes": meta["nodes"], "rights": meta["rights"], "statement": meta["statement"]}))
    for w, r in res.get("per_width", {}).items():
        print("%s: %s" % (w, json.dumps({k: r[k] for k in ("candidate", "blank", "beats_blank")})))
    if a.result:
        Path(a.result).write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
