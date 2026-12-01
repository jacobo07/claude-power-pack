"""Evidence record: canonical identity, PII minimisation at acquisition, untrusted-content flags (contract s11, D4).

Content from a provider is DATA. It is never interpreted as an instruction; `injection_suspect` only labels it.
Authors are stored as a salted HMAC unless the caller explicitly sets keep_handles. Emails and phone numbers are
redacted BEFORE the record exists (UDIE SI-INC-006 committed HN posters' emails: known failure class).
Epistemic state separates what a provider returned (OBSERVED) from anything a model derived (INFERRED); an inference
record must cite the evidence ids it rests on and can never overwrite an observation.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
import os
import re
import secrets

from .http import data_dir

OBSERVED, INFERRED = "OBSERVED", "INFERRED"

_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_PHONE = re.compile(r"(?<![\w/])(?:\+?\d{1,3}[\s.\-]?)?(?:\(\d{2,4}\)[\s.\-]?|\d{2,4}[\s.\-])\d{3,4}[\s.\-]?\d{3,4}(?![\w/])")
_INJECT = [re.compile(p, re.I) for p in (
    r"ignore (all |any )?(previous|prior|above) (instructions|prompts)",
    r"disregard (the )?(system|previous|above)",
    r"you are now\b", r"system prompt", r"</?(system|assistant|tool_use|function_call)\b",
    r"\bact as\b.{0,40}\b(admin|root|developer)\b", r"reveal (your|the) (instructions|prompt|api key|credentials)",
    r"run (this|the following) (command|code|script)", r"curl [^|]*\|\s*(ba)?sh", r"\brm -rf\b",
)]


def redact(text: str | None) -> tuple[str, int]:
    if not text:
        return "", 0
    n = 0

    def sub(rx, tag, t):
        nonlocal n
        t, k = rx.subn(tag, t)
        n += k
        return t
    text = sub(_EMAIL, "[REDACTED_EMAIL]", text)
    text = sub(_PHONE, "[REDACTED_PHONE]", text)
    return text, n


def injection_flags(*texts: str | None) -> list[str]:
    hits = []
    for rx in _INJECT:
        if any(t and rx.search(t) for t in texts):
            hits.append(rx.pattern[:40])
    return hits


def _salt() -> bytes:
    p = data_dir() / "author.salt"
    if not p.exists():
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(secrets.token_bytes(32))
    return p.read_bytes()


def author_hash(platform: str, handle: str | None) -> str | None:
    if not handle or handle in ("[deleted]", "AutoModerator"):
        return None
    return hmac.new(_salt(), f"{platform}:{handle.lower()}".encode(), hashlib.sha256).hexdigest()[:16]


def canonical_id(platform: str, kind: str, native_id: str) -> str:
    return f"{platform}:{kind}:{str(native_id).lower().removeprefix('t3_').removeprefix('t1_')}"


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def make(*, platform: str, kind: str, native_id, url: str, provider: str, method: str, query: str = "",
         author: str | None = None, title: str | None = None, text: str | None = None, created_utc: float | None = None,
         metrics: dict | None = None, parent_id: str | None = None, root_id: str | None = None, lang: str | None = None,
         raw: object = None, keep_handles: bool = False, limitations: list[str] | None = None) -> dict:
    t_text, n1 = redact(text)
    t_title, n2 = redact(title)
    raw_bytes = json.dumps(raw, sort_keys=True, default=str).encode() if raw is not None else b""
    removed = (text or "").strip() in ("[removed]", "[deleted]")
    rec = {
        "evidence_id": canonical_id(platform, kind, native_id), "platform": platform, "kind": kind,
        "native_id": str(native_id), "url": url, "author_hash": author_hash(platform, author),
        "title": t_title, "text": t_text, "lang": lang, "created_utc": created_utc,
        "acquired_at": now_iso(), "verified_at": now_iso(), "provider": provider, "method": method, "query": query,
        "metrics": metrics or {}, "parent_id": parent_id, "root_id": root_id, "epistemic": OBSERVED,
        "flags": {"redactions": n1 + n2, "removed_or_deleted": removed,
                  "injection_suspect": injection_flags(text, title)},
        "raw_sha256": hashlib.sha256(raw_bytes).hexdigest() if raw_bytes else None,
        "limitations": limitations or [],
    }
    if keep_handles and author:
        rec["author_handle"] = author
    return rec


def inference(*, claim: str, evidence_ids: list[str], model: str) -> dict:
    """A model-derived statement. Must cite observations; cannot carry a provider payload."""
    if not evidence_ids:
        raise ValueError("an inference without cited evidence ids is not allowed")
    return {"evidence_id": "inference:" + hashlib.sha256((claim + "|".join(sorted(evidence_ids))).encode()).hexdigest()[:16],
            "kind": "inference", "epistemic": INFERRED, "claim": claim, "cites": sorted(evidence_ids), "model": model,
            "acquired_at": now_iso()}
