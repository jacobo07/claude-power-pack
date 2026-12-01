"""Polite, ledgered HTTP for USIE providers (stdlib only).

Rules enforced here, not left to callers (MISSION D8, contract s10):
  * one request at a time per host, minimum interval between requests to a host;
  * honest User-Agent, never rotated; no cookies, no credentials sent;
  * retries decided by error CLASS: only TRANSPORT and UNAVAILABLE_5XX retry, bounded (default 1), with backoff;
    RATE_LIMITED, CHALLENGE and BLOCKED are never retried and never bypassed;
  * every attempt is appended to the request ledger (cost = 0 EUR for the free providers);
  * a 200 is not success: HTML where JSON was asked, or an anti-bot challenge page, is classified, not passed on.
Outcome vocabulary: OK, RATE_LIMITED, CHALLENGE, BLOCKED, NOT_FOUND, UNAVAILABLE, TRANSPORT, BAD_PAYLOAD, BUDGET.
"""
from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

USER_AGENT = "usie-research/0.1 (Claude Power Pack social-intelligence; public data, honest client)"
DEFAULT_MIN_INTERVAL = 1.0
RETRYABLE = {"TRANSPORT", "UNAVAILABLE"}

_lock_by_host: dict[str, threading.Lock] = {}
_last_by_host: dict[str, float] = {}
_guard = threading.Lock()


def data_dir() -> Path:
    p = Path(os.environ.get("USIE_DATA", str(Path.home() / "missions" / "usie-data")))
    p.mkdir(parents=True, exist_ok=True)
    return p


CHALLENGE_MARKERS = ("verifying your browser", "antibot", "captcha", "anomaly-modal", "unusual traffic",
                     "are you a robot", "cf-challenge", "just a moment", "blocked by network security")


@dataclass
class Response:
    outcome: str
    status: int | None = None
    body: bytes = b""
    seconds: float = 0.0
    url: str = ""
    attempts: int = 1
    detail: str = ""
    headers: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.outcome == "OK"

    def json(self):
        return json.loads(self.body.decode("utf-8", "replace"))

    def text(self) -> str:
        return self.body.decode("utf-8", "replace")


def classify(status: int | None, body: bytes, want_json: bool, content_type: str = "") -> tuple[str, str]:
    head = body[:4000].decode("utf-8", "replace").lower()
    if status is None:
        return "TRANSPORT", "no HTTP status"
    if status == 429:
        return "RATE_LIMITED", "HTTP 429"
    if status in (401, 403, 451, 418):
        marker = any(m in head for m in CHALLENGE_MARKERS)
        return ("CHALLENGE" if marker else "BLOCKED"), f"HTTP {status}"
    if status == 422 and ("slow down" in head or "timeout" in head):
        return "RATE_LIMITED", "HTTP 422 provider says timeout/slow down"
    if status == 404:
        return "NOT_FOUND", "HTTP 404"
    if status >= 500 or status == 408:
        return "UNAVAILABLE", f"HTTP {status}"
    if 200 <= status < 300:
        if any(m in head for m in CHALLENGE_MARKERS) and not head.lstrip().startswith(("{", "[")):
            return "CHALLENGE", "HTTP 200 carrying an anti-bot challenge page"
        if want_json:
            try:
                json.loads(body.decode("utf-8", "replace"))
            except ValueError:
                return "BAD_PAYLOAD", f"HTTP {status} but body is not JSON ({content_type or 'no content-type'})"
        return "OK", f"HTTP {status}"
    return "BLOCKED", f"HTTP {status}"


def _ledger(rec: dict) -> None:
    try:
        with open(data_dir() / "requests.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
    except OSError:
        pass  # ledger failure must not hide the response; the CLI reports ledger health separately


def request_count(since_ts: float = 0.0, provider: str | None = None) -> int:
    p = data_dir() / "requests.jsonl"
    if not p.is_file():
        return 0
    n = 0
    for line in p.read_text(errors="replace").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("ts", 0) >= since_ts and (provider is None or r.get("provider") == provider):
            n += 1
    return n


def fetch(url: str, *, provider: str, purpose: str = "", want_json: bool = True, timeout: float = 25.0,
          min_interval: float = DEFAULT_MIN_INTERVAL, retries: int = 1, max_bytes: int = 5_000_000,
          budget: int | None = None, transport=None) -> Response:
    """One logical request. `transport(url, headers, timeout)->(status, headers, body)` is injectable for fault tests."""
    host = urllib.parse.urlsplit(url).netloc
    if budget is not None and request_count(time.time() - 86400, provider) >= budget:
        r = Response("BUDGET", url=url, detail=f"provider {provider} request budget {budget}/24h exhausted")
        _ledger({"ts": time.time(), "provider": provider, "url": url, "outcome": "BUDGET", "cost_eur": 0.0})
        return r
    with _guard:
        lk = _lock_by_host.setdefault(host, threading.Lock())
    attempts = 0
    while True:
        attempts += 1
        with lk:
            wait = min_interval - (time.time() - _last_by_host.get(host, 0.0))
            if wait > 0:
                time.sleep(wait)
            t0 = time.time()
            status, hdrs, body = (transport or _urllib)(url, {"User-Agent": USER_AGENT, "Accept": "application/json, text/html;q=0.5"}, timeout, max_bytes)
            _last_by_host[host] = time.time()
        secs = time.time() - t0
        outcome, detail = classify(status, body, want_json, hdrs.get("content-type", "") if hdrs else "")
        _ledger({"ts": t0, "provider": provider, "host": host, "url": url[:300], "purpose": purpose, "status": status,
                 "outcome": outcome, "seconds": round(secs, 3), "bytes": len(body), "attempt": attempts, "cost_eur": 0.0})
        if outcome in RETRYABLE and attempts <= retries:
            time.sleep(min(2.0 * attempts, 5.0))  # bounded backoff, never recursive
            continue
        return Response(outcome, status, body, secs, url, attempts, detail, dict(hdrs or {}))


def _urllib(url: str, headers: dict, timeout: float, max_bytes: int):
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read(max_bytes)
    except urllib.error.HTTPError as e:
        try:
            body = e.read(max_bytes)
        except OSError:
            body = b""
        return e.code, {k.lower(): v for k, v in (e.headers or {}).items()}, body
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return None, {"x-error": str(e)[:200]}, b""
