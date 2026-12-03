"""Discourse forums through the router (idea: Niall Gallacher). Offline: injected transports, injected certified state.

Each gate has a case that must pass and a case that must be refused, so a gate that always says yes fails here."""
import json

import pytest

from modules.usie import certify as C
from modules.usie import http as H
from modules.usie import router as R
from modules.usie.store import Store

STATES = {"discourse": {"forum_search": (C.VERIFIED, "test"), "forum_thread": (C.VERIFIED, "test")}}

SEARCH = {"grouped_search_result": {"term": "invoice"},
          "posts": [{"id": 77, "topic_id": 5, "post_number": 3, "username": "maria", "created_at": "2026-11-02T10:00:00Z",
                     "blurb": "we moved invoicing to a spreadsheet and lost a week", "like_count": 4},
                    {"id": 78, "username": "no_topic"}],
          "topics": [{"id": 5, "title": "How do you invoice?", "slug": "how-do-you-invoice"}]}
TOPIC = {"id": 5, "title": "How do you invoice?", "slug": "how-do-you-invoice",
         "post_stream": {"stream": [101, 102, 103], "posts": [
             {"id": 101, "post_number": 1, "username": "maria", "created_at": "2026-11-02T10:00:00Z",
              "cooked": "<p>First line</p><script>alert(1)</script><p>Second <b>line</b></p>"},
             {"id": 102, "post_number": 2, "username": "li", "reply_to_post_number": 1, "cooked": "<p>same here</p>"}]}}


@pytest.fixture(autouse=True)
def _data(tmp_path, monkeypatch):
    monkeypatch.setenv("USIE_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("USIE_CERT_DIR", str(tmp_path / "certs"))
    monkeypatch.setattr(H, "DEFAULT_MIN_INTERVAL", 0.0)


def fake(routes, seen=None):
    def t(url, headers, timeout, max_bytes):
        if seen is not None:
            seen.append(url)
        for key, body in routes.items():
            if key in url:
                return 200, {"content-type": "application/json"}, json.dumps(body).encode()
        return 404, {}, b""
    return t


def run(op, args, transport, store=None):
    return R.run(op, args, states=STATES, transport=transport, min_interval=0, store=store)


def test_forum_search_returns_candidates_from_that_forum():
    seen = []
    res = run("forum", {"forum": "community.example.org", "query": "invoice"}, fake({"/search.json": SEARCH}, seen))
    assert res["status"] == R.OK and len(res["candidates"]) == 1          # the post with no topic is dropped, not invented
    c = res["candidates"][0]
    assert c["url"] == "https://community.example.org/t/how-do-you-invoice/5/3"
    assert c["evidence_id"] == "forum:post:community.example.org/p/77" and c["author_hash"] and "maria" not in json.dumps(c)
    assert seen == ["https://community.example.org/search.json?q=invoice"]


def test_a_site_that_is_not_discourse_is_not_read_as_no_results():
    res = run("forum", {"forum": "shop.example.com", "query": "invoice"}, fake({"/search.json": {"products": []}}))
    assert res["status"] != R.OK and not res.get("candidates")
    assert res["attempts"][0]["outcome"] == "BAD_PAYLOAD"


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1", "http://forum.example.org", "forum.example.org/admin",
                                  "forum.example.org:8080", "nas.local", "user@forum.example.org", ""])
def test_unsafe_or_malformed_hosts_are_refused_before_any_request(host):
    seen = []
    res = run("forum", {"forum": host, "query": "x"}, fake({"/search.json": SEARCH}, seen))
    assert res["status"] == R.REFUSED and seen == []


def test_forum_thread_stores_posts_as_text_and_says_what_it_did_not_read(tmp_path):
    store = Store()
    try:
        res = run("forum_thread", {"forum": "community.example.org", "native_id": "5"}, fake({"/t/5.json": TOPIC}), store)
        assert res["status"] == R.OK and len(res["evidence_ids"]) == 2
        first = store.get("forum:post:community.example.org/p/101")
        reply = store.get("forum:comment:community.example.org/p/102")
        assert first is not None and reply is not None
        assert "alert" not in json.dumps(first["text"]) and "Second line" in first["text"] and "<b>" not in first["text"]
        assert any("first 2 of 3 posts" in x for x in first["limitations"])
    finally:
        store.close()


def test_a_404_from_a_guessed_forum_is_never_an_empty_answer():
    res = run("forum", {"forum": "blog.example.com", "query": "invoice"}, fake({}))
    assert res["status"] == R.UNAVAILABLE and "not a Discourse" in res["reason"] and "candidates" not in res
    ok = run("forum", {"forum": "community.example.org", "query": "invoice"}, fake({"/search.json": SEARCH}))
    assert ok["status"] == R.OK


def test_forum_thread_needs_a_numeric_topic_id():
    seen = []
    res = run("forum_thread", {"forum": "community.example.org", "native_id": "../admin"}, fake({}, seen))
    assert res["status"] == R.REFUSED and seen == []


def test_forum_ops_never_route_to_reddit_or_x():
    plan = R.select("forum", states={**STATES, "arctic_shift": {"search_subreddit": (C.VERIFIED, "t")}})
    assert [c[0] for c in plan.chosen] == ["discourse"]
    plan = R.select("community", states={**STATES, "arctic_shift": {"search_subreddit": (C.VERIFIED, "t")}})
    assert "discourse" not in [c[0] for c in plan.chosen]
