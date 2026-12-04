#!/usr/bin/env python3
"""Acquire a URL into a UWRE run. Run through the Playwright shim on GEX44:
    python3 tools/uwre_pw_shim.py tools/uwre_acquire.py URL RUN_ID [--root DIR] [--allowed-use owned|licensed|authorised_clone|public_reference_study|unknown] [--note TEXT]
Exit 0 ok, 2 bad args, 4 refused by robots.txt, 1 failure."""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from modules.uwre import acquire_dna, store  # noqa: E402


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="uwre_acquire")
    p.add_argument("url"); p.add_argument("run_id"); p.add_argument("--root"); p.add_argument("--note", default="")
    p.add_argument("--allowed-use", dest="allowed_use"); p.add_argument("--settle-ms", type=int, default=3500)
    a = p.parse_args(argv)
    try:
        run = store.Run.open(a.run_id, a.root)
    except FileNotFoundError:
        run = store.Run.create(a.run_id, {"kind": "url", "ref": a.url}, a.root)
    try:
        out, ran = run.run_stage("acquire", lambda: acquire_dna.acquire(a.url, run, a.allowed_use, a.note, settle_ms=a.settle_ms),
                                 {"url": a.url, "allowed_use": a.allowed_use, "settle_ms": a.settle_ms})
    except acquire_dna.RobotsRefusal as e:
        print("REFUSED:", e); return 4
    import json
    print(json.dumps({"ran": ran, "run_dir": str(run.dir), **(out or {})}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
