"""CODEX_HOME resolution and the write guard every Codex-side write goes through.

Rules enforced by assert_codex_target (T-02-01, T-02-02):
  * the target lies inside codex_home;
  * no component below codex_home is a secret name (auth*, *credential*, *token*);
    the name is judged BEFORE any filesystem call, and a secret-named file is never opened;
  * the target never lies under <user home>/.claude (HR-001).
"""
from __future__ import annotations

import os
from pathlib import Path


def resolve_codex_home(override=None, env=None) -> Path:
    """Precedence: override, then env CODEX_HOME, then ~/.codex. Never creates the directory."""
    env = os.environ if env is None else env
    raw = override if override else env.get("CODEX_HOME")
    base = Path(raw) if raw else Path.home() / ".codex"
    return Path(os.path.abspath(os.path.expanduser(str(base))))


def is_secret_name(name: str) -> bool:
    low = name.lower()
    return low.startswith("auth") or "credential" in low or "token" in low


def _norm(p) -> str:
    return os.path.normcase(os.path.abspath(str(p)))


def _under(path: str, root: str) -> bool:
    return path == root or path.startswith(root.rstrip("\\/") + os.sep)


def assert_codex_target(codex_home, target) -> Path:
    """Return the checked absolute target path or raise ValueError naming the broken rule."""
    home_abs = os.path.abspath(str(codex_home))
    raw = str(target)
    tgt_abs = os.path.abspath(raw if os.path.isabs(raw) else os.path.join(home_abs, raw))

    # Rule: never under ~/.claude (judged lexically first, then on the resolved path below).
    claude = _norm(Path.home() / ".claude")
    if _under(_norm(tgt_abs), claude):
        raise ValueError(f"rule no-claude-home: {tgt_abs} is under {claude}")

    # Rule: inside codex_home.
    if not _under(_norm(tgt_abs), _norm(home_abs)):
        raise ValueError(f"rule inside-codex-home: {tgt_abs} is outside {home_abs}")

    # Rule: secret names, lexical, before any filesystem call.
    rel_parts = Path(os.path.relpath(tgt_abs, home_abs)).parts
    for part in rel_parts:
        if is_secret_name(part):
            raise ValueError(f"rule secret-name: component {part!r} is secret-named")

    # Symlink/junction escape: re-check on the resolved path.
    real = os.path.realpath(tgt_abs)
    real_home = os.path.realpath(home_abs)
    if _under(_norm(real), _norm(Path.home() / ".claude")):
        raise ValueError(f"rule no-claude-home: {real} resolves under ~/.claude")
    if not _under(_norm(real), _norm(real_home)):
        raise ValueError(f"rule inside-codex-home: {real} resolves outside {real_home}")
    return Path(tgt_abs)


def write_file(codex_home, rel: str, data: bytes) -> Path:
    """Guarded write. Creates parent directories; never opens an existing secret-named file."""
    target = assert_codex_target(codex_home, rel)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "wb") as fh:
        fh.write(data)
    return target
