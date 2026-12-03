"""Offline tests: specs build, paid provider makes zero requests, wrappers share one upstream, probes use controls.
Synthetic transports validate probe logic only; real verdicts are the saved certs."""
import json

import pytest

from modules.usie import certify as C
from modules.usie import http as H
from modules.usie import providers as P


@pytest.fixture(autouse=True)
def _data(tmp_path, monkeypatch):
    monkeypatch.setenv("USIE_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("USIE_CERT_DIR", str(tmp_path / "certs"))
    monkeypatch.setattr(H, "DEFAULT_MIN_INTERVAL", 0.0)


def fake(routes):
    def t(url, headers, timeout, max_bytes):
        for key, body in routes.items():
            if key in url:
                return 200, {"content-type": "application/json"}, json.dumps(body).encode()
        return 404, {}, b""
    return t


def test_registry_builds_and_ids_unique():
    reg = P.registry()
    assert len(reg) == 16 and "x_api_paid" in reg and "discourse" in reg


def test_paid_provider_makes_no_request():
    before = H.request_count()
    cert = C.certify_provider(P.registry()["x_api_paid"])
    assert H.request_count() == before
    assert {r["state"] for r in cert["capabilities"].values()} == {C.PENDING}


def test_mcp_wrappers_share_arctic_upstream():
    reg = P.registry()
    ids = ["arctic_shift", "arctic_shift_mcp_brayanguinand", "arctic_shift_mcp_second", "fxtwitter"]
    groups = C.independent_groups(ids, {i: reg[i].upstream for i in ids})
    assert len(groups) == 2


def test_arctic_search_verified_with_controls():
    t = fake({"subreddit=smallbusiness": {"data": [{"id": "3yyr4m"}]}, "usie_no_such_sub": {"data": []}})
    cert = C.certify_capability(P.arctic(t), "search_subreddit")
    assert cert["state"] == C.VERIFIED


def test_arctic_negative_control_false_positive_degrades():
    t = fake({"subreddit=smallbusiness": {"data": [{"id": "3yyr4m"}]}, "usie_no_such_sub": {"data": [{"id": "x"}]}})
    assert C.certify_capability(P.arctic(t), "search_subreddit")["state"] == C.DEGRADED


def test_arctic_global_keyword_search_unsupported():
    assert C.certify_capability(P.arctic(), "global_keyword_search")["state"] == C.UNSUPPORTED


def test_nitter_challenge_or_shutdown_is_obsolete():
    def t(url, headers, timeout, max_bytes):
        return 200, {"content-type": "text/html"}, b"<html>service shut down</html>"
    spec = P.nitter(t)
    # page answers 200 but lacks tweets: positive control not found -> DEGRADED, never VERIFIED
    assert C.certify_capability(spec, "search")["state"] in (C.DEGRADED, C.OBSOLETE)


def test_searxng_challenge_never_bypassed():
    def t(url, headers, timeout, max_bytes):
        return 200, {"content-type": "text/html"}, b"<html>Verifying your browser</html>"
    assert C.certify_capability(P.searxng_public(t), "search")["state"] == C.UNAVAILABLE


def test_repo_of():
    assert P.repo_of("https://github.com/a/b/tree/x") == "a/b" and P.repo_of("https://x.com/a") is None


def test_nitter_offline_page_is_obsolete():
    def t(url, headers, timeout, max_bytes):
        return 200, {"content-type": "text/html"}, b'<meta name="description" content="nitter.net is offline.">'
    assert C.certify_capability(P.nitter(t), "search")["state"] == C.OBSOLETE


def test_fxtwitter_not_found_is_a_clean_negative():
    def t(url, headers, timeout, max_bytes):
        if "status/20" in url and "9999" not in url:
            return 200, {"content-type": "application/json"}, b'{"code":200,"tweet":{"id":"20"}}'
        return 404, {}, b'{"code":404,"message":"NOT_FOUND","tweet":null}'
    assert C.certify_capability(P.fxtwitter(t), "retrieve_by_id")["state"] == C.VERIFIED


def test_discourse_verified_with_controls():
    t = fake({"q=invoice": {"grouped_search_result": {}, "posts": [{"id": 9, "topic_id": 3, "blurb": "use invoice ninja"}]},
              "q=usienosuch": {"grouped_search_result": {}, "posts": []}})
    assert C.certify_capability(P.discourse(t), "forum_search")["state"] == C.VERIFIED


def test_discourse_negative_control_with_hits_degrades():
    t = fake({"q=invoice": {"grouped_search_result": {}, "posts": [{"id": 9, "topic_id": 3, "blurb": "x"}]},
              "q=usienosuch": {"grouped_search_result": {}, "posts": [{"id": 1, "topic_id": 1, "blurb": "y"}]}})
    assert C.certify_capability(P.discourse(t), "forum_search")["state"] == C.DEGRADED


def test_discourse_thread_not_found_is_clean_negative():
    t = fake({"/t/1.json": {"id": 1, "post_stream": {"posts": [{"id": 1, "post_number": 1}]}}})
    assert C.certify_capability(P.discourse(t), "forum_thread")["state"] == C.VERIFIED


def test_jina_reddit_403_is_unavailable():
    def t(url, headers, timeout, max_bytes):
        return 200, {"content-type": "text/plain"}, b"Warning: Target URL returned error 403: Forbidden"
    assert C.certify_capability(P.jina_reddit(t), "search")["state"] == C.UNAVAILABLE
