"""Provenance end to end (gate G09): every acquisition is kept; the store never loses where an item came from."""
from modules.usie import evidence as E
from modules.usie.store import Store
from .test_store_common import rec, _data  # noqa: F401


def test_every_sighting_kept_in_order_with_provider_method_query():
    s = Store()
    s.put(rec(provider="arctic_shift", method="posts/search", query="press releases"), investigation="inv1")
    s.put(rec(provider="mcp_wrapper", method="search", query="other"), investigation="inv2")
    pv = s.provenance("reddit:post:3yyr4m")
    assert [p["provider"] for p in pv] == ["arctic_shift", "mcp_wrapper"]
    assert pv[0]["query"] == "press releases" and pv[1]["investigation"] == "inv2" and pv[0]["acquired_at"]


def test_record_carries_times_and_raw_hash():
    r = rec()
    for k in ("acquired_at", "verified_at", "provider", "method", "raw_sha256", "url"):
        assert r[k]


def test_inference_distinct_and_must_cite_stored_evidence():
    s = Store()
    s.put(rec())
    inf = E.inference(claim="owners ask about press releases", evidence_ids=["reddit:post:3yyr4m"], model="m")
    s.put_inference(inf)
    assert s.get(inf["evidence_id"]) is None            # not an observation
    import pytest
    with pytest.raises(ValueError):
        s.put(inf)                                      # cannot masquerade as an observation
    with pytest.raises(ValueError):
        s.put_inference(E.inference(claim="x", evidence_ids=["reddit:post:nope"], model="m"))
    with pytest.raises(ValueError):
        E.inference(claim="x", evidence_ids=[], model="m")
