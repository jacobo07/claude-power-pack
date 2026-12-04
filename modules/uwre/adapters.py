"""Adapters: presence + version/hash check of every owner UWRE calls. Nothing is imported or run here.

An owner reported `ok` here has been FOUND, not exercised: exercising is the job of the stage that calls it (Phase 3+).
"""
from __future__ import annotations

import glob
import hashlib
import os
import importlib.util
import shutil
from pathlib import Path

PP = Path(__file__).resolve().parents[2]
VENDORED = ("anydesign", "image-calco", "reverse-engineer-anything", "video-reverse-engineering")
TOOLS = {"visual_residual": "tools/visual_residual.py", "design_gate": "tools/design_gate.py"}


CACHE_DIRS = {"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"}


def vendored_hash(name: str) -> str:
    """Recipe recorded in NOTICE.md: sha256 over lines "<file sha256>  <path relative to the skill dir>", sorted by path
    string, NOTICE.md and tool cache dirs excluded (a stray .ruff_cache once got into a recorded hash, 2026-12-03)."""
    root = PP / "skills" / name
    rel = sorted((p.relative_to(root).as_posix(), p) for p in root.rglob("*")
                 if p.is_file() and p.name != "NOTICE.md" and not CACHE_DIRS.intersection(p.relative_to(root).parts))
    lines = ["%s  %s" % (hashlib.sha256(p.read_bytes()).hexdigest(), r) for r, p in rel]
    return hashlib.sha256(("\n".join(lines) + "\n").encode()).hexdigest()


def _notice_hash(name: str):
    n = PP / "skills" / name / "NOTICE.md"
    if not n.exists():
        return None
    for ln in n.read_text(encoding="utf-8").splitlines():
        if "Content hash" in ln and "`" in ln:
            return ln.split("`")[1]
    return None


def check_all() -> dict:
    out = {}
    for n in VENDORED:
        d = PP / "skills" / n
        if not (d / "SKILL.md").exists():
            out[n] = {"state": "missing", "detail": "skills/%s/SKILL.md absent" % n}
        elif not (d / "NOTICE.md").exists():
            out[n] = {"state": "no_notice", "detail": "vendored without NOTICE.md (licence unrecorded)"}
        else:
            want, got = _notice_hash(n), vendored_hash(n)
            out[n] = {"state": "found" if want == got else "hash_mismatch", "recorded": want, "actual": got}
    for n, rel in TOOLS.items():
        out[n] = {"state": "found" if (PP / rel).exists() else "missing", "path": rel}
    # `python -I` hides the user site where pip put playwright on GEX44, so look there too (found != launchable:
    # the pinned chromium needs tools/uwre_pw_shim.py, see Phase 1 EVIDENCE row 4).
    pw = importlib.util.find_spec("playwright") or glob.glob(os.path.expanduser("~/.local/lib/python3*/site-packages/playwright"))
    out["playwright"] = {"state": "found" if pw else "missing", "detail": "python module; launch Chromium through tools/uwre_pw_shim.py"}
    for b in ("ffmpeg", "codex"):
        out[b] = {"state": "found" if shutil.which(b) else "missing", "path": shutil.which(b)}
    return out
