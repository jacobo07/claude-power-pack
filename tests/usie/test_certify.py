"""Plumbing + contract tests for modules.usie.certify and modules.usie.http.
Synthetic transports validate logic only; they never certify a real provider (that is the certs/ evidence)."""
import datetime as dt
import json

import pytest

from modules.usie import certify as C
from modules.usie import http as H


@pytest.fixture(autouse=True)
def _data(tmp_path, monkeypatch):
    monkeypatch.setenv("USIE_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("USIE_CERT_DIR", str(tmp_path / "certs"))


def spec(**kw):
    base = dict(id="p", name="P", kind="api", upstream=["u1"], terms_url="t", license="MIT", account_required=False,
                provider_account_or_key=False, cookies_required=False, cost_eur_per_request=0.0,
                declared={"search": True, "thread": False})
    base.update(kw)
    return C.ProviderSpec(**base)


def pr(outcome="OK", items=1, matched=True, seconds=0.5):
    return lambda: C.ProbeResult(outcome, items, matched, seconds)


def state(s, cap="search"):
    return C.certify_capability(s, cap)["state"]


def test_verified_needs_positive_and_negative():
    assert state(spec(probes={"search": C.Probe(pr(), pr(items=0, matched=False))})) == C.VERIFIED


def test_positive_without_negative_is_only_observed():
    assert state(spec(probes={"search": C.Probe(pr(), None)})) == C.OBSERVED


def test_false_positive_negative_degrades():
    assert state(spec(probes={"search": C.Probe(pr(), pr(matched=True))})) == C.DEGRADED


def test_answering_without_known_case_is_degraded_not_absence():
    rec = C.certify_capability(spec(probes={"search": C.Probe(pr(items=3, matched=False), pr("OK", 0, False))}), "search")
    assert rec["state"] == C.DEGRADED and "NOT evidence of absence" in rec["reason"]


def test_slow_is_degraded():
    assert state(spec(probes={"search": C.Probe(pr(seconds=20), pr("OK", 0, False))})) == C.DEGRADED


@pytest.mark.parametrize("outcome,want", [("CHALLENGE", C.UNAVAILABLE), ("BLOCKED", C.UNAVAILABLE),
                                          ("RATE_LIMITED", C.UNAVAILABLE), ("TRANSPORT", C.UNAVAILABLE),
                                          ("NOT_FOUND", C.UNSUPPORTED), ("BAD_PAYLOAD", C.DEGRADED)])
def test_failure_classes_map_to_states(outcome, want):
    assert state(spec(probes={"search": C.Probe(pr(outcome, 0, False), None)})) == want


def test_obsolete_only_with_evidence_and_failed_probe():
    s = spec(probes={"search": C.Probe(pr("BLOCKED", 0, False), None)}, obsolete_evidence={"search": "shutdown notice"})
    assert state(s) == C.OBSOLETE
    s2 = spec(probes={"search": C.Probe(pr("BLOCKED", 0, False), None)})
    assert state(s2) == C.UNAVAILABLE   # same failure without evidence of withdrawal is NOT obsolete


def test_pending_authorisation_never_calls_probe():
    called = []
    s = spec(probes={"search": C.Probe(lambda: called.append(1) or C.ProbeResult("OK"), None)},
             pending_authorisation={"search": "paid"})
    assert state(s) == C.PENDING and not called


def test_declared_false_is_unsupported_and_no_probe_is_declared():
    assert state(spec(), "thread") == C.UNSUPPORTED
    assert state(spec(), "search") == C.DECLARED


def test_expired_evidence_is_unknown_not_verified():
    s = spec(probes={"search": C.Probe(pr(), pr("OK", 0, False))})
    cert = C.certify_provider(s)
    now = dt.datetime.now(dt.timezone.utc)
    assert C.effective_state(cert, "search", now)[0] == C.VERIFIED
    assert C.effective_state(cert, "search", now + dt.timedelta(days=8))[0] == C.UNKNOWN
    assert C.effective_state(None, "search")[0] == C.UNKNOWN
    assert C.effective_state(cert, "nope")[0] == C.UNKNOWN


def test_save_load_roundtrip():
    cert = C.certify_provider(spec(probes={"search": C.Probe(pr(), pr("OK", 0, False))}))
    C.save(cert)
    assert C.load("p")["capabilities"]["search"]["state"] == C.VERIFIED
    assert C.load("absent") is None


def test_shared_upstream_is_not_independent():
    ups = {"api": ["arctic-db"], "mcp1": ["arctic-db"], "mcp2": ["arctic-db"], "hn": ["hn-db"]}
    groups = C.independent_groups(list(ups), ups)
    assert len(groups) == 2 and sorted(map(len, groups)) == [1, 3]


def test_transitive_upstream_sharing_collapses():
    ups = {"a": ["x"], "b": ["x", "y"], "c": ["y"]}
    assert len(C.independent_groups(["a", "b", "c"], ups)) == 1


# ---- http ----
def tr(*responses):
    it = iter(responses)
    calls = []

    def t(url, headers, timeout, max_bytes):
        calls.append(headers)
        return next(it)
    t.calls = calls
    return t


def test_200_html_challenge_is_not_ok():
    t = tr((200, {"content-type": "text/html"}, b"<title>Verifying your browser...</title>"))
    r = H.fetch("https://x.test/a", provider="x", transport=t, min_interval=0)
    assert r.outcome == "CHALLENGE" and not r.ok


def test_200_html_when_json_wanted_is_bad_payload():
    t = tr((200, {}, b"<html>hello</html>"))
    assert H.fetch("https://x.test/a", provider="x", transport=t, min_interval=0).outcome == "BAD_PAYLOAD"


def test_challenge_and_429_never_retried():
    for status, body, want in ((429, b"", "RATE_LIMITED"), (403, b"captcha", "CHALLENGE")):
        t = tr((status, {}, body), (200, {}, b"{}"))
        r = H.fetch("https://x.test/a", provider="x", transport=t, min_interval=0, retries=3)
        assert r.outcome == want and len(t.calls) == 1


def test_transport_failure_retries_bounded():
    t = tr((None, {}, b""), (None, {}, b""), (None, {}, b""))
    import modules.usie.http as mod
    mod.time.sleep = lambda s: None  # no real backoff in tests
    r = H.fetch("https://x.test/a", provider="x", transport=t, min_interval=0, retries=1)
    assert r.outcome == "TRANSPORT" and r.attempts == 2 and len(t.calls) == 2


def test_honest_user_agent_and_no_cookies():
    t = tr((200, {}, b"{}"))
    H.fetch("https://x.test/a", provider="x", transport=t, min_interval=0)
    assert t.calls[0]["User-Agent"].startswith("usie-research/") and "Cookie" not in t.calls[0]


def test_budget_exhaustion_blocks_before_transport():
    ok = lambda: tr((200, {}, b"{}"))
    H.fetch("https://x.test/a", provider="b", transport=ok(), min_interval=0, budget=1)
    t = tr((200, {}, b"{}"))
    r = H.fetch("https://x.test/a", provider="b", transport=t, min_interval=0, budget=1)
    assert r.outcome == "BUDGET" and not t.calls


def test_every_attempt_is_ledgered_with_zero_cost():
    H.fetch("https://x.test/a", provider="led", transport=tr((200, {}, b"{}")), min_interval=0)
    rows = [json.loads(x) for x in (H.data_dir() / "requests.jsonl").read_text().splitlines()]
    assert rows[-1]["provider"] == "led" and rows[-1]["cost_eur"] == 0.0 and rows[-1]["outcome"] == "OK"
