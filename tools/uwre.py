#!/usr/bin/env python3
"""Entry point for /uwre. Works under `python3 -I` (which ignores PYTHONPATH and cwd): puts the repo root on sys.path itself."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from modules.uwre.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
