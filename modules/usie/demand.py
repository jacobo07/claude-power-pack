"""Consumer exports (contract sections 13 and 14): stored OBSERVED evidence -> JSON for other systems.

Two consumers, both read through the CLI/JSON, never by import (UDIE SI-D8):
  * `udie`  : UDIE SignalItem-shaped items (absent = None, never 0 or ''), plus a demand profile.
  * `copy`  : aggregate, author-free themes for humanistic-copy; every theme is a HYPOTHESIS input, never a claim.

Demand dimensions stay distinct. Social posts can only observe some of them; the rest are UNKNOWN, not zero.
Votes/scores are never converted into market size.
"""
from __future__ import annotations

import datetime as dt
import re

from . import queries as Q
from .store import Store

DIMENSIONS = ("search", "conversational", "unmet", "transactional", "emerging", "geographic", "latent")
# Which dimensions a social post can honestly evidence, and by which cue family.
_CUE_DIM = {"unmet_needs": "unmet", "purchase_barriers": "transactional", "competitors": "transactional", "emerging": "emerging"}
_NOT_OBSERVABLE = {
    "search": "search volume is not observable from social posts; needs a search-demand source",
    "latent": "latent demand is an inference; it cannot be OBSERVED in posts",
    "geographic": "records carry no reliable location; posts are not geolocated by the providers",
}
_CAVEAT = {
    "conversational": "discussion is not purchase; counts are posts retrieved, not population",
    "unmet": "expressed wish/need wording, not willingness to pay",
    "transactional": "purchase-related TALK (price, barriers, competitors), not transactions or behaviour",
    "emerging": "recency wording in a convenience sample, not a trend estimate without a baseline",
}
THEMES = ("problems", "alternatives", "frustrations", "purchase_barriers", "objections", "unmet_needs", "vocabulary", "competitors")


def platform_bias(platforms: set[str]) -> dict:
    return {
        "platforms_in_sample": sorted(platforms),
        "coverage": "Reddit: community and archive access; X: retrieval by id and links only, no search. Coverage is partial and provider-dependent.",
        "population": "Reddit and X users are not the general population; skews younger, more online, English-dominant.",
        "sampling": "convenience sample from the queries made; engagement metrics are not calibrated to any market.",
        "language": "lexical cue sets are English and partly Spanish; other languages are under-detected.",
        "deleted_content": "removed/deleted posts are retained as tombstones and carry no usable text.",
    }


def _records(store: Store, investigation: str | None) -> list[dict]:
    q = "SELECT DISTINCT e.evidence_id FROM evidence e"
    args: tuple = ()
    if investigation:
        q += " JOIN sighting s ON s.evidence_id=e.evidence_id WHERE s.investigation=?"
        args = (investigation,)
    q += " ORDER BY e.evidence_id"
    out = []
    for (eid,) in store.db.execute(q, args).fetchall():
        r = store.get(eid)
        if r and not r["_store"]["tombstone"]:
            out.append(r)
    return out


def _text(r: dict) -> str:
    return ((r.get("title") or "") + " " + (r.get("text") or "")).strip()


def _usable(r: dict) -> bool:
    t = (r.get("text") or "").strip().lower()
    return bool(_text(r)) and t not in ("[removed]", "[deleted]")


def demand_profile(recs: list[dict]) -> dict:
    prof = {d: {"status": "UNKNOWN", "n_items": 0, "evidence_ids": [], "caveat": _NOT_OBSERVABLE.get(d, "")} for d in DIMENSIONS}
    usable = [r for r in recs if _usable(r)]
    prof["conversational"] = {"status": "OBSERVED" if usable else "UNKNOWN", "n_items": len(usable),
                              "evidence_ids": [r["evidence_id"] for r in usable], "caveat": _CAVEAT["conversational"]}
    for dim in ("unmet", "transactional", "emerging"):
        cues = [c for fam, d in _CUE_DIM.items() if d == dim for c in Q.CUES[fam]]
        hit = [r["evidence_id"] for r in usable if any(c in _text(r).lower() for c in cues)]
        # zero hits in a non-empty sample is a measured zero for THIS sample; empty sample is UNKNOWN
        prof[dim] = {"status": "OBSERVED" if usable else "UNKNOWN", "n_items": len(hit), "evidence_ids": hit, "caveat": _CAVEAT[dim]}
    return prof


def _iso_date(created_utc) -> str | None:
    if not isinstance(created_utc, (int, float)):
        return None
    return dt.datetime.fromtimestamp(created_utc, dt.timezone.utc).strftime("%Y-%m-%d")


def signal_item(r: dict, tenant: str, source: str = "usie") -> dict:
    """UDIE SignalItem fields exactly (extra=forbid on their side). No author, no inferred values."""
    m = r.get("metrics")
    return {
        "tenant": tenant, "source": f"{source}-{r['platform']}", "url": r["url"], "canonical_url": r["url"],
        "title": r.get("title") or "", "summary": (r.get("text") or "")[:600],
        "published_at": _iso_date(r.get("created_utc")), "acquired_at": r["acquired_at"],
        "engagement": dict(m) if m else None, "raw_sha256": r["raw_sha256"],
        "method": f"usie:{r['provider']}:{r['method']}", "query": r.get("query") or "",
    }


def export_udie(store: Store, tenant: str, investigation: str | None = None) -> dict:
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}", tenant):
        raise ValueError(f"invalid tenant id {tenant!r}")
    recs = _records(store, investigation)
    if not recs:
        return {"status": "EMPTY", "reason": "no stored evidence for this investigation; this is not evidence of no demand",
                "items": [], "demand_profile": demand_profile([]), "platform_bias": platform_bias(set())}
    items = [signal_item(r, tenant) for r in recs if r.get("url") and r.get("raw_sha256")]
    return {"status": "OK", "investigation": investigation, "items": items,
            "usie_evidence_ids": {i["url"]: r["evidence_id"] for i, r in zip(items, recs)},
            "demand_profile": demand_profile(recs), "platform_bias": platform_bias({r["platform"] for r in recs})}


def export_copy(store: Store, investigation: str | None = None) -> dict:
    recs = [r for r in _records(store, investigation) if _usable(r)]
    themes = {}
    for t in THEMES:
        hit = [r["evidence_id"] for r in recs if any(c in _text(r).lower() for c in Q.CUES.get(t, ()))]
        themes[t] = {"n_items": len(hit), "evidence_ids": hit, "status": "HYPOTHESIS_INPUT"}
    return {"status": "OK" if recs else "EMPTY", "investigation": investigation, "n_items": len(recs),
            "use": "inputs to communication hypotheses; verify before any commercial claim; aggregate patterns, no individual profiling",
            "themes": themes, "platform_bias": platform_bias({r["platform"] for r in recs})}
