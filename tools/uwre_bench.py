#!/usr/bin/env python3
"""Phase 7 benchmark runner. Through the Playwright shim:
    python3 tools/uwre_pw_shim.py tools/uwre_bench.py CASE_ID FIXTURE.html ALLOWED_USE WORKDIR [--pool DIR] [--arms heal,skip]
Prints the metrics JSON."""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from modules.uwre import bench  # noqa: E402


def main(argv=None):
    p = argparse.ArgumentParser(prog="uwre_bench")
    p.add_argument("case"); p.add_argument("fixture"); p.add_argument("allowed_use"); p.add_argument("work")
    p.add_argument("--pool"); p.add_argument("--arms", default="heal,skip")
    a = p.parse_args(argv)
    r = bench.run_case(a.case, a.fixture, a.allowed_use, a.work, a.pool, tuple(a.arms.split(",")))
    print(json.dumps(r, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
