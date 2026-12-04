#!/usr/bin/env python3
"""value_receipt.py -- what evidence of a real first value looks like (HFPE HF-04).

A first value is an EFFECT a person can benefit from (a report delivered, a result
produced, an account that is actually usable). Activity is not value: a click, an
install, a dismissal, a page view and a queued request all happen whether or not anything
was delivered, so counting them as value turns "the user did something" into "the user
got something".

This module is the typed, versioned, PURE definition of the receipt a live first value
must cite. It has no store, no bus and no clock: the caller supplies the time and the set
of idempotency keys already seen, and persistence stays the caller's problem. Nothing here
performs I/O or holds module state, and no input shape raises.

`is_activity` is the one definition of the activity vocabulary (EN + ES, accent-folded,
word-boundary matched). It is a LEXICAL guard: it recognises the common activity words
and nothing else, so a first_value that describes an activity in other words passes it.
The limits are recorded in CDIO-07; the guard narrows the lie, it does not close it.
"""
from __future__ import annotations

import re
import unicodedata


def _fold(text: str) -> str:
    """Lower-case and strip combining marks, so 'instalación' == 'instalacion'."""
    return "".join(ch for ch in unicodedata.normalize("NFKD", text.lower())
                   if not unicodedata.combining(ch))


# Each entry is a regex fragment over FOLDED text. Source: HFPE spec
# vault/specs/human-first-value-realization.md finding F7 (activity is not value) and
# HFPE-PHASES.md HF-04 (click, install, dismiss, page view, queued request; EN + ES).
_ACTIVITY = (
    # EN
    r"click(?:s|ed|ing)?",
    r"install(?:s|ed|ing|ation|ations)?",
    r"dismiss(?:es|ed|ing|al)?",
    r"page[ _-]?views?",
    r"(?:viewed|view|viewing)[ _-]+(?:of[ _-]+)?(?:the[ _-]+)?page",
    r"(?:request[ _-]+)?queued(?:[ _-]+request)?",
    r"queue(?:s|ing)?[ _-]+(?:a[ _-]+)?request",
    r"submit(?:s|ted|ting)?",
    # ES
    r"clic(?:s|k|ks)?",
    r"instalacion(?:es)?",
    r"instalad[oa]s?",
    r"instalar",
    r"descart(?:ar|ado|ada|es|e)",
    r"vistas?[ _-]+de[ _-]+pagina",
    r"pagina[ _-]+vista",
    r"solicitud[ _-]+en[ _-]+cola",
)
_ACTIVITY_RX = re.compile(r"(?<!\w)(?:" + "|".join(_ACTIVITY) + r")(?!\w)")
_MAX_TEXT = 2000


def is_activity(text) -> bool:
    """True when `text` names an activity (click, install, dismiss, page view, queued
    request, submit; EN + ES). Not text, or empty, is False: absence is not activity."""
    try:
        if not isinstance(text, str) or not text.strip():
            return False
        return bool(_ACTIVITY_RX.search(_fold(text[:_MAX_TEXT])))
    except Exception:  # noqa: BLE001 -- a guard fault must not raise into the gate
        return False


__all__ = ["is_activity"]
