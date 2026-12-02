"""Generic provider capability certification (contract s7). Source-agnostic: nothing here knows X or Reddit.

A provider declares capabilities; each capability is certified INDEPENDENTLY by a probe pair:
  positive control: a request whose answer is known to exist (e.g. a known post id, a term that must match);
  negative control: a request that must come back empty / not-found (a nonsense id), proving the probe can say "no".
States (what the record says, never what the docs say):
  DECLARED              claimed by docs/spec, never exercised.
  OBSERVED              real response with items, but a control is missing or inconclusive.
  VERIFIED              positive control found AND negative control correctly empty, within TTL.
  DEGRADED              answers, but the positive control failed or the payload is partial/slow.
  UNAVAILABLE           transport/5xx/rate-limit/anti-bot challenge: cannot answer now. Never bypassed.
  UNSUPPORTED           the provider states or demonstrates it does not offer this.
  PENDING_AUTHORISATION needs a payment/account/key this run does not hold; never called.
  OBSOLETE              evidence the capability was withdrawn (e.g. a shutdown notice), probe confirms it.
  UNKNOWN               no evidence, or the evidence is older than its TTL.
A zero-result search is not evidence of absence unless the positive control for that provider found its known case.
"""
from __future__ import annotations

import datetime as dt
import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable

DECLARED, OBSERVED, VERIFIED, DEGRADED = "DECLARED", "OBSERVED", "VERIFIED", "DEGRADED"
UNAVAILABLE, UNSUPPORTED, PENDING, OBSOLETE, UNKNOWN = ("UNAVAILABLE", "UNSUPPORTED", "PENDING_AUTHORISATION",
                                                         "OBSOLETE", "UNKNOWN")
STATES = (DECLARED, OBSERVED, VERIFIED, DEGRADED, UNAVAILABLE, UNSUPPORTED, PENDING, OBSOLETE, UNKNOWN)
USABLE = (VERIFIED,)            # the router selects only these by default
DEFAULT_TTL_DAYS = 7
SLOW_SECONDS = 8.0

ROOT = Path(__file__).resolve().parents[2]


def cert_dir() -> Path:
    p = Path(os.environ.get("USIE_CERT_DIR", str(ROOT / "vault" / "programs" / "usie" / "certs")))
    p.mkdir(parents=True, exist_ok=True)
    return p


@dataclass
class ProbeResult:
    """What one control observed. `outcome` is the transport outcome vocabulary of http.py."""
    outcome: str
    items: int = 0
    matched: bool = False          # positive: the known case was found. negative: a false positive was returned.
    seconds: float = 0.0
    detail: str = ""
    request: str = ""
    status: int | None = None
    version: str = ""


@dataclass
class Probe:
    positive: Callable[[], ProbeResult] | None = None
    negative: Callable[[], ProbeResult] | None = None


@dataclass
class ProviderSpec:
    id: str
    name: str
    kind: str                                   # api | mcp-wrapper | meta-search | resolver | reader | paid-api | historical-archive
    upstream: list[str]                         # shared upstream ids: two providers sharing one are not independent
    terms_url: str
    license: str
    account_required: bool | None               # account at the PLATFORM (X/Reddit)
    provider_account_or_key: bool | None        # account/API key at the provider itself
    cookies_required: bool | None
    cost_eur_per_request: float | None          # None = unknown, never 0 by default
    declared: dict[str, bool]                   # capability -> declared by docs
    probes: dict[str, Probe] = field(default_factory=dict)
    pending_authorisation: dict[str, str] = field(default_factory=dict)   # capability -> blocker text
    obsolete_evidence: dict[str, str] = field(default_factory=dict)       # capability -> evidence url/text
    notes: str = ""


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def certify_capability(spec: ProviderSpec, cap: str, now: dt.datetime | None = None) -> dict:
    now = now or _now()
    rec = {"provider": spec.id, "capability": cap, "at": now.isoformat(timespec="seconds"),
           "declared": bool(spec.declared.get(cap)), "ttl_days": DEFAULT_TTL_DAYS,
           "conditions": {"client": "modules.usie.http", "terms_url": spec.terms_url, "kind": spec.kind}}
    if cap in spec.pending_authorisation:
        rec.update(state=PENDING, reason=spec.pending_authorisation[cap], controls={})
        return rec
    probe = spec.probes.get(cap)
    if probe is None or probe.positive is None:
        rec.update(state=UNSUPPORTED if spec.declared.get(cap) is False else DECLARED,
                   reason="no probe defined" if spec.declared.get(cap) is not False else "provider does not offer it",
                   controls={})
        return rec
    pos = probe.positive()
    controls = {"positive": asdict(pos)}
    neg = None
    if probe.negative is not None and pos.outcome == "OK":
        neg = probe.negative()
        controls["negative"] = asdict(neg)
    rec["controls"] = controls
    if pos.version:
        rec["provider_version"] = pos.version
    if pos.outcome != "OK":
        if cap in spec.obsolete_evidence:
            rec.update(state=OBSOLETE, reason=f"withdrawn: {spec.obsolete_evidence[cap]}; probe: {pos.outcome} {pos.detail}")
        elif pos.outcome in ("CHALLENGE", "BLOCKED"):
            rec.update(state=UNAVAILABLE, reason=f"access-controlled ({pos.outcome}: {pos.detail}); not bypassed")
        elif pos.outcome == "NOT_FOUND":
            rec.update(state=UNSUPPORTED, reason=f"endpoint not offered ({pos.detail})")
        elif pos.outcome == "BAD_PAYLOAD":
            rec.update(state=DEGRADED, reason=f"answers but payload unusable ({pos.detail})")
        else:
            rec.update(state=UNAVAILABLE, reason=f"{pos.outcome}: {pos.detail}")
        return rec
    if not pos.matched:
        rec.update(state=DEGRADED, reason="positive control not found although the provider answered "
                                          f"({pos.items} items): a zero/other result from it is NOT evidence of absence")
        return rec
    if neg is None:
        rec.update(state=OBSERVED, reason="positive control found; no negative control defined")
    elif neg.outcome == "OK" and not neg.matched:
        slow = pos.seconds > SLOW_SECONDS
        rec.update(state=DEGRADED if slow else VERIFIED,
                   reason=(f"slow ({pos.seconds:.1f}s > {SLOW_SECONDS}s)" if slow else "positive found, negative empty"))
    elif neg.outcome == "OK" and neg.matched:
        rec.update(state=DEGRADED, reason="negative control returned a false positive: provider cannot say no")
    else:
        rec.update(state=OBSERVED, reason=f"positive found; negative control inconclusive ({neg.outcome})")
    return rec


def certify_provider(spec: ProviderSpec, caps: list[str] | None = None) -> dict:
    out = {}
    for cap in caps or sorted(set(spec.declared) | set(spec.probes) | set(spec.pending_authorisation)):
        out[cap] = certify_capability(spec, cap)
    return {"provider": spec.id, "name": spec.name, "kind": spec.kind, "upstream": spec.upstream,
            "terms_url": spec.terms_url, "license": spec.license, "account_required": spec.account_required,
            "provider_account_or_key": spec.provider_account_or_key, "cookies_required": spec.cookies_required,
            "cost_eur_per_request": spec.cost_eur_per_request, "notes": spec.notes, "capabilities": out}


def save(cert: dict) -> Path:
    p = cert_dir() / f"{cert['provider']}.json"
    p.write_text(json.dumps(cert, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return p


def load(provider_id: str) -> dict | None:
    p = cert_dir() / f"{provider_id}.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def effective_state(cert: dict | None, cap: str, now: dt.datetime | None = None) -> tuple[str, str]:
    """State the router may rely on: missing or expired evidence is UNKNOWN, never VERIFIED."""
    now = now or _now()
    if not cert or cap not in cert.get("capabilities", {}):
        return UNKNOWN, "no certification record"
    rec = cert["capabilities"][cap]
    if rec["state"] in (PENDING, UNSUPPORTED, OBSOLETE):
        return rec["state"], rec.get("reason", "")
    age = now - dt.datetime.fromisoformat(rec["at"])
    if age > dt.timedelta(days=rec.get("ttl_days", DEFAULT_TTL_DAYS)):
        return UNKNOWN, f"evidence from {rec['at']} is older than {rec.get('ttl_days', DEFAULT_TTL_DAYS)} days: re-certify"
    return rec["state"], rec.get("reason", "")


def independent_groups(provider_ids: list[str], upstreams: dict[str, list[str]]) -> list[list[str]]:
    """Providers sharing any upstream collapse into one group: N providers != N independent sources."""
    parent = {p: p for p in provider_ids}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    by_up: dict[str, str] = {}
    for p in provider_ids:
        for u in upstreams.get(p, []):
            if u in by_up:
                parent[find(p)] = find(by_up[u])
            else:
                by_up[u] = p
    groups: dict[str, list[str]] = {}
    for p in provider_ids:
        groups.setdefault(find(p), []).append(p)
    return [sorted(g) for g in groups.values()]
