"""Resilience and fallbacks (gate G08): bounded retries, no recursion, provenance of a fallback, explicit failure."""
import json

import pytest

from modules.usie import certify as C
from modules.usie import http as H
from modules.usie import router as R
from modules.usie.selfcheck import ALL_OK, Fake, verified
from modules.usie.store import Store
from .test_store_common import _data  # noqa: F401

TWO = verified(("arctic_shift", "retrieve_by_id", C.VERIFIED), ("fxtwitter", "retrieve_by_id", C.VERIFIED))


@pytest.fixture(autouse=True)
def _nosleep(monkeypatch):
    monkeypatch.setattr(H.time, "sleep", lambda s: None)


def test_transport_failure_retries_exactly_once_then_stops():
    tr = Fake(fail={"": None})
    r = R.run("retrieve", {"native_id": "20"}, platform="x", states=ALL_OK, transport=tr, min_interval=0, store=Store())
    assert len(tr.calls) == 2                                   # 1 try + 1 retry, never more
    assert r["status"] == R.UNAVAILABLE and r["degraded"] and "failed attempt" in r["reason"] and r["attempts"][0]["outcome"] == "TRANSPORT"


def test_no_recursive_fallback_even_with_many_failing_providers():
    # three providers that could serve discover do not exist; but force reddit retrieve where only one provider exists and fails
    tr = Fake(fail={"arctic": 503})
    r = R.run("retrieve", {"native_id": "1ya1a1g"}, platform="reddit", states=ALL_OK, transport=tr, min_interval=0, store=Store())
    assert r["status"] == R.UNAVAILABLE and len(tr.calls) <= R.Budget().max_requests
    assert [a["provider"] for a in r["attempts"]] == ["arctic_shift"]      # no independent second provider: it says so instead of looping


def test_fallback_to_independent_provider_keeps_provenance_and_is_marked():
    # a synthetic second reddit provider on an independent upstream (the real world has none; this proves the mechanism)
    from modules.usie import providers as P
    specs = P.registry()
    import copy
    twin = copy.deepcopy(specs["arctic_shift"])
    twin.id, twin.upstream = "reddit_twin", ["other-upstream"]
    specs["reddit_twin"] = twin
    R.ADAPTERS[("reddit_twin", "retrieve_by_id")] = R.ADAPTERS[("arctic_shift", "retrieve_by_id")]
    try:
        # twin shares the URL host in the adapter, so make the primary fail by id and the twin succeed by call order
        n = {"i": 0}

        class Seq(Fake):
            def __call__(self, url, h, t, m):
                n["i"] += 1
                return (503, {}, b"{}") if n["i"] <= 2 else super().__call__(url, h, t, m)
        st = Store()
        states = verified(("arctic_shift", "retrieve_by_id", C.VERIFIED), ("reddit_twin", "retrieve_by_id", C.VERIFIED))
        r = R.run("retrieve", {"native_id": "1ya1a1g"}, platform="reddit", states=states, specs=specs, transport=Seq(), min_interval=0, store=st)
        assert r["status"] == R.DEGRADED and [a["provider"] for a in r["attempts"]] == ["arctic_shift", "reddit_twin"]
        rec = st.get("reddit:post:1ya1a1g")
        assert rec["provider"] == "reddit_twin" and any("fallback" in x for x in rec["limitations"])
        assert r["requests"] <= R.Budget().max_requests
    finally:
        R.ADAPTERS.pop(("reddit_twin", "retrieve_by_id"), None)


def test_wrapper_over_same_upstream_is_not_offered_as_fallback():
    p = R.select("retrieve", "reddit", states=verified(("arctic_shift", "retrieve_by_id", C.VERIFIED),
                                                       ("arctic_shift_mcp_brayanguinand", "retrieve_by_id", C.VERIFIED)))
    assert [c[0] for c in p.chosen] == ["arctic_shift"]


def test_bad_payload_and_challenge_are_failures_not_data():
    for body in (b"<html>verifying your browser</html>", b"not json"):
        r = R.run("retrieve", {"native_id": "20"}, platform="x", states=ALL_OK, transport=Fake(fail={"fxtwitter": body}), min_interval=0, store=Store())
        assert r["status"] == R.UNAVAILABLE and not r.get("evidence_ids")


def test_not_found_is_a_valid_empty_answer_not_a_failure():
    r = R.run("retrieve", {"native_id": "9"}, platform="x", states=ALL_OK, transport=Fake(fail={"fxtwitter": 404}), min_interval=0, store=Store())
    assert r["status"] == R.OK and r["evidence_ids"] == []


def test_cache_serves_repeat_without_a_request():
    st, tr = Store(), Fake()
    R.run("retrieve", {"native_id": "20"}, platform="x", states=ALL_OK, transport=tr, min_interval=0, store=st)
    r = R.run("retrieve", {"native_id": "20"}, platform="x", states=ALL_OK, transport=tr, min_interval=0, store=st)
    assert len(tr.calls) == 1 and r["cached"] and r["requests"] == 0


def test_restart_keeps_evidence_and_ledger():
    st = Store()
    R.run("retrieve", {"native_id": "20"}, platform="x", states=ALL_OK, transport=Fake(), min_interval=0, store=st)
    st.close()
    st2 = Store()                                               # a new process would open the same file
    assert st2.get("x:post:20") and R.ledger_summary()["requests"] == 1


def test_corrupt_ledger_line_does_not_break_accounting():
    R.run("discover", {}, states=ALL_OK, transport=Fake(), min_interval=0)
    with open(H.data_dir() / "router_ledger.jsonl", "a") as f:
        f.write("{truncated\n")
    assert R.ledger_summary()["requests"] == 1 and H.request_count() == 1


def test_422_timeout_slow_down_is_rate_limited_not_blocked():
    from modules.usie import http as H
    assert H.classify(422, b'{"data":null,"error":"Timeout. Maybe slow down a bit"}', True)[0] == "RATE_LIMITED"
    assert H.classify(422, b'{"error":"bad param"}', True)[0] == "BLOCKED"
