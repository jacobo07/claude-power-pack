#!/usr/bin/env python3
"""human_first.py -- surface classifier for the human-first-value capability (HF-02).

HFVRS is a capability contract selected by the existing applicability engine,
not a new engine. This module is the one new decision: is the work in front of
us an END-USER surface (a person will look at or use it), a HEADLESS one (API,
library, CLI, migration, worker) or can it not be told?

Three states, never two. `unknown` exists because a self-contradicting or
unreadable input must not be rounded to either answer: rounding to applicable
would place a value obligation on headless work, and rounding to not_applicable
would hide a real user surface. The engine maps both non-applicable states to
NOT_APPLICABLE and keeps the state visible in the reason and factors.

Stdlib-only. Null-guarded: no input shape raises.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass

APPLICABLE = "applicable"
NOT_APPLICABLE = "not_applicable"
UNKNOWN = "unknown"

_OFF_VALUES = frozenset({"off", "0", "false"})


@dataclass(frozen=True)
class Surface:
    state: str                 # applicable | not_applicable | unknown
    kind: str = "unknown"      # end_user | headless | unknown
    reasons: tuple = ()
    evidence: tuple = ()


def enabled() -> bool:
    """False only for CPP_HF_VALUE in {off, 0, false} (same convention as
    CPP_CAPABILITY_INVOKE in invocation.py). Unset or anything else is on."""
    return os.environ.get("CPP_HF_VALUE", "").strip().lower() not in _OFF_VALUES


_END_USER = ("onboarding", "sign-up", "signup", "welcome screen", "dashboard",
             "landing page", "customer-facing", "end user", "new customers",
             "first result")
_HEADLESS = ("rest api", "endpoint", "handler", "backend", "library", "sdk",
             "cli", "migration", "cron", "worker")


def _hits(text: str, phrases) -> list:
    return [p for p in phrases
            if re.search(r"(?<!\w)" + re.escape(p) + r"(?!\w)", text)]


def classify(description, changed_files=None, declared_kind="") -> Surface:
    """Prompt text (+ changed files, declared kind) -> Surface. Fail-open."""
    if not enabled():
        return Surface(NOT_APPLICABLE, "unknown",
                       ("human-first value is off: CPP_HF_VALUE=off",))
    text = description.lower() if isinstance(description, str) else ""
    user = _hits(text, _END_USER)
    head = _hits(text, _HEADLESS)
    if user and head:
        return Surface(UNKNOWN, "unknown",
                       ("prompt names both an end-user and a headless surface",),
                       tuple(user + head))
    if user:
        return Surface(APPLICABLE, "end_user",
                       ("end-user surface vocabulary in the prompt",), tuple(user))
    if head:
        return Surface(NOT_APPLICABLE, "headless",
                       ("headless vocabulary in the prompt",), tuple(head))
    return Surface(NOT_APPLICABLE, "unknown", ("no surface signal",))


__all__ = ["Surface", "classify", "enabled", "APPLICABLE", "NOT_APPLICABLE", "UNKNOWN"]
