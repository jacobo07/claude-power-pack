#!/usr/bin/env python3
"""Residual instrument CLI. Run through the shim: python3 tools/uwre_pw_shim.py tools/uwre_residual.py <cmd> ...
  decompose TRUTH_RUN_DIR REBUILD_DIR WIDTH OUT_JSON [--source DIR] [--settle MS]   exit 0 OK, 2 INCONCLUSIVE, 1 otherwise
  pin TRUTH_RUN_DIR LIVE_REBUILD_DIR PINNED_DIR OUT_JSON [--verify]                 --verify only runs verify_pin (exit 0 OK)"""
import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from modules.uwre import residual as R  # noqa: E402

FIXTURE = os.path.expanduser("~/missions/uwre-data/gp1/Inmobiliaria Lujo Template #1")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("decompose")
    d.add_argument("truth"); d.add_argument("rebuild"); d.add_argument("width", type=int); d.add_argument("out")
    d.add_argument("--source", default=FIXTURE); d.add_argument("--compare-pin", default=None); d.add_argument("--settle", type=int, default=3500)
    p = sub.add_parser("pin")
    p.add_argument("truth"); p.add_argument("rebuild"); p.add_argument("pinned"); p.add_argument("out")
    p.add_argument("--verify", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "pin":
        r = R.verify_pin(a.pinned, a.out) if a.verify else R.pin(a.truth, a.rebuild, a.pinned, a.out)
        print(json.dumps(r))
        return 0 if r["status"] == R.OK else 1
    r = R.decompose(a.truth, a.rebuild, a.width, source_dir=a.source, settle_ms=a.settle)
    if a.compare_pin and r["status"] == R.OK:
        R.compare_to_pin(r, a.truth, a.rebuild, a.compare_pin)
    with open(a.out, "w") as fh:
        json.dump(r, fh, indent=1)
    print(json.dumps({k: r.get(k) for k in ("status", "reason", "aa_mad", "motion_mad", "total_mad", "hot_bands")}))
    return {R.OK: 0, R.INCONCLUSIVE: 2}.get(r["status"], 1)


if __name__ == "__main__":
    sys.exit(main())
