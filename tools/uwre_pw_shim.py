#!/usr/bin/env python3
"""Run a Playwright-based script on GEX44 where the pip playwright (1.48, wants chromium-1140) and the
installed browser (chromium-1148) do not match.

Finding (UWRE Phase 1): `python tools/verify.py` of golden path 1 fails here with
"Executable doesn't exist at ~/.cache/ms-playwright/chromium-1140/...". This shim injects
executable_path pointing at the installed chromium-1148 into BrowserType.launch, without
downloading anything and without editing the target script.
Usage: python tools/uwre_pw_shim.py SCRIPT.py [args...]   (cwd is kept)
"""
import glob
import os
import runpy
import sys

CANDIDATES = sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux/chrome")))


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    if not CANDIDATES:
        print("SHIM-ERROR: no chromium-*/chrome-linux/chrome under ~/.cache/ms-playwright")
        return 3
    exe = CANDIDATES[-1]
    from playwright.sync_api import BrowserType  # noqa: WPS433
    real = BrowserType.launch

    def launch(self, *a, **kw):
        kw.setdefault("executable_path", exe)
        return real(self, *a, **kw)

    BrowserType.launch = launch
    script = os.path.abspath(sys.argv[1])
    sys.argv = sys.argv[1:]
    runpy.run_path(script, run_name="__main__")
    return 0


if __name__ == "__main__":
    sys.exit(main())
