#!/usr/bin/env python3
"""Local aliases: keep the Owner's client-named paths and keywords OUT of this public repo.

Tracked files write `{alias:NAME}` where a real local path would name a client (e.g. a repo folder). The mapping lives in a
LOCAL file that is never committed: $PP_LOCAL_ALIASES or ~/.config/claude-power-pack/local-aliases.json

  {"paths": {"tenant-c-repo": "C:\\\\...\\\\<real folder>"}, "keywords": ["<client word>", ...]}

An alias that is not defined stays as the literal `{alias:NAME}` token: the path then does not exist, so every caller's
existing "missing repo/file" handling reports it. Nothing is guessed and nothing is silently dropped.

  python tools/local_aliases.py            # lists defined aliases (names only) and where the file is
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

TOKEN = re.compile(r"\{alias:([A-Za-z0-9_.-]+)\}")


def _file() -> Path:
    return Path(os.environ.get("PP_LOCAL_ALIASES") or Path.home() / ".config" / "claude-power-pack" / "local-aliases.json")


def _load() -> dict:
    f = _file()
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"paths": {}, "keywords": []}
    return {"paths": dict(data.get("paths") or {}), "keywords": list(data.get("keywords") or [])}


def expand(s: str) -> str:
    """Replace every defined {alias:NAME} in s; undefined tokens are left as they are."""
    paths = _load()["paths"]
    return TOKEN.sub(lambda m: paths.get(m.group(1), m.group(0)), s)


def path(name: str, default: str | None = None) -> str:
    """The local path for alias `name`, else `default`, else the literal token (which will not exist on disk)."""
    return _load()["paths"].get(name) or default or "{alias:%s}" % name


def alternation() -> str:
    """Local keywords as a regex alternation with a trailing '|' ('' when none are defined)."""
    kws = [re.escape(k) for k in _load()["keywords"] if k]
    return "|".join(kws) + "|" if kws else ""


if __name__ == "__main__":
    d = _load()
    print(json.dumps({"file": str(_file()), "exists": _file().is_file(), "paths": sorted(d["paths"]),
                      "keywords": len(d["keywords"])}, indent=1))
    sys.exit(0)
