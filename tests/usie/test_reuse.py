"""Evidence reuse between investigations, invalidation and retention (gate G13)."""
import datetime as dt

from modules.usie.store import Store
from .test_store_common import rec, _data  # noqa: F401


def test_second_investigation_reuses_cached_query_without_a_request():
    s = Store()
    s.put(rec(query="q1"), investigation="inv1")
    s.remember_query("arctic_shift", "posts/search", "Q1 ", ["reddit:post:3yyr4m"])
    assert s.reusable("arctic_shift", "posts/search", "q1") == ["reddit:post:3yyr4m"]


def test_miss_when_unknown_expired_or_invalidated():
    s = Store()
    s.put(rec())
    s.remember_query("p", "m", "q", ["reddit:post:3yyr4m"])
    assert s.reusable("p", "m", "other") is None
    assert s.reusable("p", "m", "q", max_age_days=-1) is None
    s.invalidate("reddit:post:3yyr4m", "upstream edited")
    assert s.reusable("p", "m", "q") is None and s.get("reddit:post:3yyr4m")["_store"]["stale"]


def test_retention_blanks_content_but_keeps_identity_and_provenance():
    s = Store()
    s.put(rec(text="contact me a@b.co"))
    n = s.sweep(1, now=dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=3))
    g = s.get("reddit:post:3yyr4m")
    assert n == 1 and g["text"] == "" and g["_store"]["tombstone"] and s.provenance("reddit:post:3yyr4m")
    s.put(rec(text="contact me a@b.co"))    # same item seen again: identity still collapses, tombstone stays blank
    assert s.count() == 1 and s.get("reddit:post:3yyr4m")["text"] == ""


def test_local_search_serves_stored_evidence():
    s = Store()
    s.put(rec(text="how to issue press releases"))
    assert s.search_local("press releases") == ["reddit:post:3yyr4m"]
