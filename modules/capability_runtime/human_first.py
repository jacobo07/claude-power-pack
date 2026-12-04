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

Signals come from three places and are combined by one table (see `classify`):
the prompt text (EN + ES, accent-folded, word-boundary matched), the changed
file paths (directory segments and extensions only; contents are never read),
and an optional declared kind. Declared kind is one more signal and can never
override a contradiction.

Stdlib-only. Null-guarded: no input shape raises, and an unreadable input can
never produce `applicable`.
"""
from __future__ import annotations

import os
import re
import unicodedata
from dataclasses import dataclass

APPLICABLE = "applicable"
NOT_APPLICABLE = "not_applicable"
UNKNOWN = "unknown"

_OFF_VALUES = frozenset({"off", "0", "false"})

# Bounds (T-01-03): the scan is linear over a bounded lexicon, never backtracking-heavy.
_MAX_TEXT = 20000
_MAX_FILES = 500
_MAX_PATH = 500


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


def _fold(text: str) -> str:
    """Lower-case and strip combining marks, so 'configuración' == 'configuracion'."""
    return "".join(ch for ch in unicodedata.normalize("NFKD", text.lower())
                   if not unicodedata.combining(ch))


# --- lexicons -----------------------------------------------------------------------------
# Written with their natural accents and folded when compiled, so the source stays readable
# and the matcher is accent-blind by construction.
# Source of each group: the HFPE spec vault/specs/human-first-value-realization.md (surface
# vocabulary) and HFPE-PHASES.md HF-02 (the EN/ES ordinary-prompt fixtures).
_END_USER = (
    # EN: a person looks at or uses it
    "onboarding", "sign-up", "signup", "sign up", "welcome screen", "welcome page",
    "dashboard", "landing page", "customer-facing", "end user", "end-user",
    "new customers", "new users", "first result", "empty state", "first run", "first-run",
    "screen", "mobile app", "user interface", "login page", "settings page",
    # ES
    "bienvenida", "usuarios nuevos", "configuración inicial", "panel de control",
    "pantalla", "clientes", "primera vez", "página de inicio",
)
# Work whose consumer is a program or an operator, never a person looking at a surface.
_HEADLESS = (
    # EN
    "rest api", "api", "endpoint", "handler", "backend", "sdk", "library", "libraries",
    "package", "cli", "command line", "command-line", "flag", "migration", "cron",
    "worker", "daemon", "pipeline",
    # ES
    "biblioteca", "librería", "migración", "línea de comandos",
    "proceso en segundo plano",
)


def _compile(phrases) -> re.Pattern:
    folded = sorted({_fold(p) for p in phrases}, key=len, reverse=True)   # longest first
    body = "|".join(re.escape(p) for p in folded)
    # word-boundary on both edges; optional plural so 'endpoints' / 'workers' match
    return re.compile(r"(?<!\w)(?:" + body + r")(?:e?s)?(?!\w)")


_END_USER_RX = _compile(_END_USER)
_HEADLESS_RX = _compile(_HEADLESS)

# --- changed-file rules ---------------------------------------------------------------------
_USER_SEGMENTS = frozenset({"onboarding", "screens", "pages", "views", "components",
                            "landing", "welcome", "signup"})
_USER_EXTS = frozenset({".html", ".tsx", ".jsx", ".vue", ".svelte"})
_HEADLESS_SEGMENTS = frozenset({"api", "handlers", "lib", "cmd", "migrations",
                                "workers", "scripts"})
_HEADLESS_EXTS = frozenset({".sql", ".go", ".py"})

_USER_KINDS = frozenset({"end_user", "end-user", "enduser", "user", "ui"})
_HEADLESS_KINDS = frozenset({"headless", "api", "library", "lib", "cli", "infra",
                             "infrastructure", "migration", "service", "backend"})


def _matches(rx: re.Pattern, text: str) -> list:
    seen: list = []
    for m in rx.finditer(text):
        tok = m.group(0)
        if tok not in seen:
            seen.append(tok)
    return seen


def _segments(path: str) -> list:
    """Project-relative directory/file segments, lower-cased. An absolute path is made
    relative to the working directory when it lies inside it; otherwise only its last
    three segments are used, so an unrelated ancestor ('/home/lib/') cannot speak."""
    p = path.replace("\\", "/")
    if p.startswith("/") or re.match(r"^[A-Za-z]:/", p):
        try:
            rel = os.path.relpath(p, os.getcwd()).replace("\\", "/")
            p = rel if not rel.startswith("..") else "/".join(p.split("/")[-3:])
        except ValueError:
            p = "/".join(p.split("/")[-3:])
    return [s.lower() for s in p.split("/") if s and s != "."]


def _classify_path(path: str):
    """-> 'user' | 'headless' | 'both' | None. Contents are never read."""
    segs = _segments(path)
    if not segs:
        return None
    dirs, name = segs[:-1], segs[-1]
    ext = os.path.splitext(name)[1]
    stem = os.path.splitext(name)[0]
    user = (any(s in _USER_SEGMENTS for s in dirs) or stem in _USER_SEGMENTS
            or ext in _USER_EXTS)
    head = any(s in _HEADLESS_SEGMENTS for s in dirs)
    if not user and not head and ext in _HEADLESS_EXTS:
        head = True                       # .sql/.go/.py outside any user-facing segment
    if user and head:
        return "both"
    return "user" if user else ("headless" if head else None)


def classify(description, changed_files=None, declared_kind="") -> Surface:
    """Prompt text (+ changed files, declared kind) -> Surface. Fail-open, never raises.

    Resolution table: only user-facing signals -> applicable; only headless signals ->
    not_applicable; both kinds across prompt, files and declared kind -> unknown naming both
    sides; neither -> not_applicable 'no surface signal'. Any unreadable input (a prompt that
    is not text, a changed-file list that is not a list, an entry that is not a path) makes
    the answer `unknown`: an unreadable input is never turned into a pass. `None` is an
    absent input, not an unreadable one."""
    try:
        return _classify(description, changed_files, declared_kind)
    except Exception as exc:  # noqa: BLE001 -- a classifier fault is unknown, never a pass
        return Surface(UNKNOWN, "unknown",
                       (f"classifier fault ({type(exc).__name__}); treated as unknown",))


def _classify(description, changed_files, declared_kind) -> Surface:
    if not enabled():
        return Surface(NOT_APPLICABLE, "unknown",
                       ("human-first value is off: CPP_HF_VALUE=off",))

    notes: list = []                      # reasons that do not decide, but must be visible
    unreadable: list = []
    user_ev: list = []
    head_ev: list = []

    # prompt text
    if description is None:
        text = ""
    elif isinstance(description, str):
        text = _fold(description[:_MAX_TEXT])
    else:
        text = ""
        unreadable.append(f"prompt is {type(description).__name__}, not text")
    user_ev += _matches(_END_USER_RX, text)
    head_ev += _matches(_HEADLESS_RX, text)

    # changed files
    if changed_files is None:
        files = []
    elif isinstance(changed_files, (list, tuple)):
        files = list(changed_files)[:_MAX_FILES]
    else:
        files = []
        unreadable.append(f"changed_files is {type(changed_files).__name__}, not a list")
    for f in files:
        if isinstance(f, os.PathLike):
            f = os.fspath(f)
        if not isinstance(f, str):
            unreadable.append(f"changed file entry is {type(f).__name__}, not a path")
            continue
        verdict = _classify_path(f[:_MAX_PATH])
        if verdict in ("user", "both"):
            user_ev.append(f)
        if verdict in ("headless", "both"):
            head_ev.append(f)

    # declared kind: one more signal, never an override
    if declared_kind:
        if not isinstance(declared_kind, str):
            unreadable.append("declared_kind is not text")
        else:
            k = declared_kind.strip().lower()
            if k in _USER_KINDS:
                user_ev.append(f"declared_kind={k}")
            elif k in _HEADLESS_KINDS:
                head_ev.append(f"declared_kind={k}")
            else:
                notes.append(f"declared_kind {k!r} not recognised; ignored")

    evidence = tuple(user_ev + head_ev)
    if unreadable:
        return Surface(UNKNOWN, "unknown",
                       tuple(f"unreadable input: {u}" for u in unreadable) + tuple(notes),
                       evidence)
    if user_ev and head_ev:
        return Surface(UNKNOWN, "unknown",
                       (f"end-user signal: {', '.join(user_ev)}",
                        f"headless signal: {', '.join(head_ev)}") + tuple(notes),
                       evidence)
    if user_ev:
        return Surface(APPLICABLE, "end_user",
                       (f"end-user surface signal: {', '.join(user_ev)}",) + tuple(notes),
                       tuple(user_ev))
    if head_ev:
        return Surface(NOT_APPLICABLE, "headless",
                       (f"headless signal: {', '.join(head_ev)}",) + tuple(notes),
                       tuple(head_ev))
    return Surface(NOT_APPLICABLE, "unknown", ("no surface signal",) + tuple(notes))


__all__ = ["Surface", "classify", "enabled", "APPLICABLE", "NOT_APPLICABLE", "UNKNOWN"]
