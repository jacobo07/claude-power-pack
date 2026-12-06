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

import math
import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timezone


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


# --------------------------------------------------------------------------------------
# verify_receipt
# --------------------------------------------------------------------------------------
SCHEMA = "hfpe.value_receipt/1"

ACCEPTED = "accepted"
REJECTED = "rejected"
UNKNOWN = "unknown"

REQUIRED_FIELDS = ("event", "subject", "effect", "observed_at", "source",
                   "idempotency_key", "authority", "kind")
_KINDS = frozenset({"live", "sample"})
# The only origin that can attest an effect happened. Anything a user's own device
# can assert (client, browser, device, unset) is a claim, not a receipt.
_SERVER_SOURCES = frozenset({"server"})
_DEFAULT_SKEW = 60.0


@dataclass(frozen=True)
class Verdict:
    status: str                         # accepted | rejected | unknown
    reasons: tuple = ()                 # rule identifiers and field names, never payload values
    fields_checked: tuple = ()


def _num(x):
    """A finite float, or None. bool is not a number here; huge ints do not overflow."""
    if isinstance(x, bool):
        return None
    try:
        f = float(x)
    except (TypeError, ValueError, OverflowError):
        return None
    return f if math.isfinite(f) else None


def _instant(x):
    """Epoch seconds from a number or an ISO-8601 string, else None."""
    n = _num(x)
    if n is not None:
        return n
    if isinstance(x, str) and 0 < len(x) <= 64:
        try:
            s = x.strip()
            if s.endswith(("Z", "z")):
                s = s[:-1] + "+00:00"
            dt = datetime.fromisoformat(s)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.timestamp()
        except (ValueError, OverflowError, OSError):
            return None
    return None


_MAX_FIELD = 2000        # T-02-05: a receipt field is a short identifier or sentence


def _text(x) -> bool:
    return isinstance(x, str) and bool(x.strip()) and len(x) <= _MAX_FIELD


def verify_receipt(receipt, *, expected_event, authorities, now, max_age_seconds,
                   seen_keys, clock_skew_seconds=_DEFAULT_SKEW,
                   expected_kind="live") -> Verdict:
    """Is `receipt` typed, versioned, fresh, unique, authorised, server-side proof of a
    real effect? Pure: `now` and `seen_keys` come from the caller, nothing is mutated and
    nothing is read or written. Never raises.

    accepted -- every check passed. rejected -- at least one named check failed.
    unknown  -- nothing failed but no authority was supplied to judge it against: absent
    is not zero, and an unjudged receipt is never an accepted one."""
    try:
        return _verify(receipt, expected_event, authorities, now, max_age_seconds,
                       seen_keys, clock_skew_seconds, expected_kind)
    except Exception as exc:  # noqa: BLE001 -- a verifier fault is a refusal, not a pass
        return Verdict(REJECTED, (f"verifier fault ({type(exc).__name__})",))


def _verify(receipt, expected_event, authorities, now, max_age_seconds, seen_keys,
            skew, expected_kind) -> Verdict:
    if not isinstance(receipt, Mapping):
        return Verdict(REJECTED, ("receipt missing or not a mapping",))
    reasons: list = []
    checked: list = []

    def check(name: str, ok: bool, reason: str) -> bool:
        checked.append(name)
        if not ok:
            reasons.append(reason)
        return ok

    check("schema", receipt.get("schema") == SCHEMA,
          f"schema is not {SCHEMA} (absent, wrong version or not text)")
    present = {}
    for f in REQUIRED_FIELDS:
        v = receipt.get(f)
        present[f] = (_text(v) if f != "observed_at"
                      else v is not None and not isinstance(v, bool))
        check(f"field:{f}", present[f], f"required field {f} missing, empty or over-long")

    # source: only the server can attest an effect
    if present["source"]:
        src = receipt["source"]
        check("source", isinstance(src, str) and src in _SERVER_SOURCES,
              "source is client-asserted, not server-side")

    # kind
    if present["kind"]:
        kind = receipt["kind"]
        if kind not in _KINDS:
            check("kind", False, "kind is not one of live, sample")
        else:
            check("kind", kind == expected_kind,
                  f"kind is {kind}, presented as {expected_kind}"
                  if kind == "sample" else f"kind is {kind}, expected {expected_kind}")

    # event: must be the expected one, and an activity can never be a value event
    exp_ok = _text(expected_event)
    check("expected_event", exp_ok, "expected_event not supplied")
    if present["event"] and exp_ok:
        check("event", receipt["event"] == expected_event,
              "event does not match the expected event")
        check("event-not-activity",
              not is_activity(receipt["event"]) and not is_activity(expected_event),
              "event is an activity (click, install, dismiss, page view, queued request), "
              "not a value")

    # freshness
    t_now, t_obs = _num(now), _instant(receipt.get("observed_at"))
    age_limit, skew_n = _num(max_age_seconds), _num(skew)
    if present["observed_at"]:
        if check("observed_at", t_obs is not None, "observed_at is not a readable time"):
            if t_now is None or age_limit is None or skew_n is None:
                check("clock", False, "now, max_age_seconds or skew not usable")
            else:
                age = t_now - t_obs
                check("fresh", age <= age_limit, "receipt is stale (older than max_age)")
                check("not-future", age >= -skew_n,
                      "receipt is future-dated beyond the clock-skew allowance")

    # uniqueness (the caller owns the set; it is only ever read)
    if present["idempotency_key"]:
        if seen_keys is None:
            seen_ok = True
        else:
            try:
                seen_ok = receipt["idempotency_key"] not in seen_keys
            except TypeError:
                seen_ok = False
                reasons.append("seen_keys is not a container of keys")
        check("idempotency", seen_ok, "duplicate idempotency key (receipt already used)")

    # a constant that looks like a measurement
    if "time_since_completed_ms" in receipt:
        tsc = _num(receipt.get("time_since_completed_ms"))
        if tsc is None:
            check("time_since_completed_ms", False,
                  "time_since_completed_ms is not a finite number")
        elif tsc == 0:
            measured = (_instant(receipt.get("started_at")) is not None
                        and _instant(receipt.get("completed_at")) is not None)
            check("time_since_completed_ms", measured,
                  "time_since_completed_ms is a literal 0 with no measured start and end: "
                  "a constant, not a measurement")
        elif tsc < 0:
            check("time_since_completed_ms", False, "time_since_completed_ms is negative")

    if reasons:
        return Verdict(REJECTED, tuple(reasons), tuple(checked))

    # authority: judged last so a malformed receipt is rejected, not merely unknown
    try:
        auths = set(authorities) if authorities is not None and not isinstance(
            authorities, (str, bytes)) else None
    except TypeError:
        auths = None
    if not auths:
        return Verdict(UNKNOWN, ("no authority supplied to judge the receipt against",),
                       tuple(checked) + ("authority",))
    checked.append("authority")
    if receipt["authority"] not in auths:
        return Verdict(REJECTED, ("authority is not in the allowed set",), tuple(checked))
    return Verdict(ACCEPTED, (), tuple(checked))


__all__ = ["is_activity", "verify_receipt", "Verdict", "SCHEMA",
           "ACCEPTED", "REJECTED", "UNKNOWN"]
