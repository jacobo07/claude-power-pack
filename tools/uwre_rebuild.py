#!/usr/bin/env python3
"""Rebuild an acquired UWRE run and measure it against the original capture. Run through the Playwright shim:
    python3 tools/uwre_pw_shim.py tools/uwre_rebuild.py RUN_ID OUT_DIR [--root DIR] [--verify]
--verify serves OUT_DIR on a free local port, captures it at the run's widths with the same capture code as acquisition, and
reports per width: page-height delta, share of DOM boxes within 2 px of the original, mean absolute pixel difference of the
full-page screenshots, and the SAME measurements on a negative control (rebuilt boxes shifted 20 px down; screenshot shifted
20 px). A metric that does not get worse on the control is reported as blind, not as a pass.
Exit 0 ok, 1 failure, 5 verification instrument blind."""
import argparse
import functools
import http.server
import json
import os
import socket
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from modules.uwre import acquire as A, rebuild as R, store  # noqa: E402

TOL = 2.0
SHIFT = 20


def _flat(n, out=None):
    out = [] if out is None else out
    out.append(n)
    for k in n["kids"]:
        if isinstance(k, dict):
            _flat(k, out)
    return out


def _within(a, b, dy=0.0):
    return all(abs(x - (y + (dy if i == 1 else 0))) <= TOL for i, (x, y) in enumerate(zip(a["rect"], b["rect"])))


def _serve(directory):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(directory))
    h.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


def verify(run, out_dir):
    import cv2
    import numpy as np
    from playwright.sync_api import sync_playwright
    dna = run.load_dna()
    ev = dna["evidence"]
    ship = dna["source"]["rights"].get("allowed_use", {}).get("value") in R.OWNED_LIKE
    widths = sorted(int(k.split("_")[-1]) for k in ev if k.startswith("e_dom_"))
    srv, port = _serve(out_dir)
    tmp = Path(tempfile.mkdtemp(prefix="uwre-rb-"))
    res = {}
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            try:
                for w in widths:
                    orig = json.loads((run.dir / ev["e_dom_%d" % w]["path"]).read_text())
                    cap, top, full, _ = A.capture_viewport(br, "http://127.0.0.1:%d/index.html" % port, w, tmp / ("s%d" % w), {}, 2500)
                    fo, fn = _flat(orig["tree"]), _flat(cap["tree"])
                    r = {"page_height_original": orig["head"]["scrollH"], "page_height_rebuilt": cap["head"]["scrollH"],
                         "nodes_original": len(fo), "nodes_rebuilt": len(fn)}
                    if [n["tag"] for n in fo] == [n["tag"] for n in fn]:
                        r["boxes_within_2px"] = round(sum(_within(a, b) for a, b in zip(fo, fn)) / len(fo), 4)
                        r["boxes_within_2px_negative_control"] = round(sum(_within(a, b, SHIFT) for a, b in zip(fo, fn)) / len(fo), 4)
                    else:
                        r["boxes_within_2px"] = None
                        r["note"] = "tag sequences differ; box comparison not possible"
                    ref = cv2.imread(str(run.dir / ev["e_shot_full_%d" % w]["path"]))
                    new = cv2.imread(str(full))
                    if not ship:
                        r["pixel_mad"] = None
                        r["pixel_note"] = "not applicable: reference content was withheld, so pixels differ by design"
                    elif ref is not None and new is not None:
                        hh = min(ref.shape[0], new.shape[0]) - SHIFT
                        ww = min(ref.shape[1], new.shape[1])
                        a, b = ref[:hh, :ww].astype(np.int16), new[:hh, :ww].astype(np.int16)
                        r["pixel_mad"] = round(float(np.abs(a - b).mean()), 3)
                        r["pixel_mad_negative_control"] = round(float(np.abs(a[:hh - SHIFT] - b[SHIFT:hh]).mean()), 3)
                    res[str(w)] = r
            finally:
                br.close()
    finally:
        srv.shutdown()
    blind = [w for w, r in res.items()
             if (r.get("boxes_within_2px") is not None and r["boxes_within_2px_negative_control"] >= r["boxes_within_2px"])
             or (r.get("pixel_mad") is not None and r["pixel_mad_negative_control"] <= r["pixel_mad"])]
    return res, blind


def main(argv=None):
    p = argparse.ArgumentParser(prog="uwre_rebuild")
    p.add_argument("run_id"); p.add_argument("out_dir"); p.add_argument("--root"); p.add_argument("--verify", action="store_true")
    a = p.parse_args(argv)
    run = store.Run.open(a.run_id, a.root)
    out, ran = run.run_stage("rebuild", lambda: R.rebuild(run, a.out_dir), {"out_dir": a.out_dir})
    doc = {"ran": ran, **(out or {})}
    code = 0
    if a.verify:
        res, blind = verify(run, a.out_dir)
        doc["verification"] = res
        doc["instrument_blind_widths"] = blind
        code = 5 if blind else 0
    print(json.dumps(doc, indent=1, ensure_ascii=False))
    return code


if __name__ == "__main__":
    sys.exit(main())
