"""Cost and request budgets (gate G11): every request is ledgered, ceilings are enforced, unknown price is never free."""
import pytest

from modules.usie import certify as C
from modules.usie import http as H
from modules.usie import providers as P
from modules.usie import router as R
from modules.usie.selfcheck import ALL_OK, Fake, verified
from .test_store_common import _data  # noqa: F401


@pytest.fixture(autouse=True)
def _nosleep(monkeypatch):
    monkeypatch.setattr(H.time, "sleep", lambda s: None)


def test_every_request_is_in_both_ledgers():
    tr = Fake()
    R.run("discover", {}, states=ALL_OK, transport=tr, min_interval=0)
    assert H.request_count() == len(tr.calls) == 1
    s = R.ledger_summary()
    assert s["requests"] == 1 and s["calls"] == 1 and s["cost_eur"] == 0.0 and "hn_algolia_x_discovery" in s["by_provider"]


def test_per_provider_request_budget_stops_before_the_network():
    tr = Fake()
    b = R.Budget(per_provider_24h=2, max_providers=1)
    for _ in range(2):
        assert R.run("discover", {}, states=ALL_OK, transport=tr, budget=b, min_interval=0)["status"] == R.OK
    r = R.run("discover", {}, states=ALL_OK, transport=tr, budget=b, min_interval=0)
    assert r["status"] == R.UNAVAILABLE and r["attempts"][0]["outcome"] == "BUDGET" and len(tr.calls) == 2  # no third request


def test_requests_per_call_are_bounded_by_policy():
    tr = Fake(fail={"": None})   # everything fails at transport level
    b = R.Budget()
    r = R.run("discover", {}, states=ALL_OK, transport=tr, budget=b, min_interval=0)
    assert len(tr.calls) <= b.max_requests and r["requests"] == len(tr.calls)


def test_paid_provider_needs_ceiling_and_known_price():
    specs = P.registry()
    st = verified(("fxtwitter", "retrieve_by_id", C.VERIFIED))
    specs["fxtwitter"].cost_eur_per_request = 0.01
    assert not R.select("retrieve", "x", states=st, specs=specs).chosen                      # ceiling 0 EUR
    assert R.select("retrieve", "x", states=st, specs=specs, budget=R.Budget(max_eur=0.05)).chosen
    specs["fxtwitter"].cost_eur_per_request = None
    assert not R.select("retrieve", "x", states=st, specs=specs, budget=R.Budget(max_eur=99)).chosen


def test_paid_x_api_is_never_called_by_default():
    p = R.select("search", "x")
    assert "x_api_paid" not in [c[0] for c in p.chosen]
    assert not any(k[0] == "x_api_paid" for k in R.ADAPTERS)


def test_cost_is_recorded_per_request_when_a_provider_has_a_price():
    specs = P.registry()
    specs["fxtwitter"].cost_eur_per_request = 0.01
    r = R.run("retrieve", {"native_id": "20"}, platform="x", states=verified(("fxtwitter", "retrieve_by_id", C.VERIFIED)), specs=specs,
              transport=Fake(), budget=R.Budget(max_eur=1.0), min_interval=0, use_cache=False)
    assert r["cost_eur"] == 0.01 and R.ledger_summary()["cost_eur"] == 0.01
