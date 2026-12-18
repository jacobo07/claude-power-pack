"""Redact private names from the compiled artifacts that live in the PUBLIC repo.

The hard-rule sources (~/.claude rules, project UKDLs) name real people, so every compile copied those
names into vault/hard_rules/compiled/rules_db.json and rejections.md, and the next push re-published
them. The names to hide are the terms of the local push denylist (tools/leak_prepush.py reads the same
file), which never enters the repo. The digest under ~/.claude stays unredacted: it is local only.

No denylist on this machine = nothing can be redacted; the text is returned unchanged and the caller
is told so (the pre-push leak check still refuses a push that carries a listed name).
"""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path

REDACTED_MARK = "[private]"
_LEAK = Path(__file__).resolve().parents[2] / "tools" / "leak_prepush.py"


def _leak_module():
    spec = importlib.util.spec_from_file_location("_pp_leak_prepush", _LEAK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_patterns() -> list[re.Pattern] | None:
    """The denylist terms as compiled patterns, or None when this machine has no denylist."""
    mod = _leak_module()
    return mod.load_terms(mod.denylist_path())


def redact(text: str, patterns: list[re.Pattern] | None) -> tuple[str, int]:
    """(redacted text, number of replacements). patterns None or empty -> unchanged, 0."""
    n = 0
    for p in patterns or []:
        text, k = p.subn(REDACTED_MARK, text)
        n += k
    return text, n
