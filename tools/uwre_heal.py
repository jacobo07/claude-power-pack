#!/usr/bin/env python3
"""Self-healing loop on a rebuilt site. Through the Playwright shim:
    python3 tools/uwre_pw_shim.py tools/uwre_heal.py RUN_ID OUT_DIR [--root DIR] [--max-rounds N]
Freezes the judge in the run (once), then compare -> diagnose -> repair -> independent re-verify, capped rounds.
Exit 0 judge PASS after healing, 1 not healed (report says why), 4 judge changed after freeze."""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from modules.uwre import heal as H, judge as J, store  # noqa: E402


def main(argv=None):
    p = argparse.ArgumentParser(prog="uwre_heal")
    p.add_argument("run_id"); p.add_argument("out_dir"); p.add_argument("--root"); p.add_argument("--max-rounds", type=int, default=H.MAX_ROUNDS)
    a = p.parse_args(argv)
    run = store.Run.open(a.run_id, a.root)
    if a.root:
        os.environ["UWRE_RUNS"] = a.root
    try:
        rep = H.heal(run, a.out_dir, a.max_rounds)
    except J.JudgeNotFrozen as e:
        print("JUDGE-NOT-FROZEN:", e)
        return 4
    print(json.dumps({k: v for k, v in rep.items() if k not in ("per_width_before", "per_width_after")}, indent=1, ensure_ascii=False))
    return 0 if rep["verdict_after"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
