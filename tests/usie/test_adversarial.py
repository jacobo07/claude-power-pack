"""Contract s20: adversarial classes not already pinned by the G08/G14/G15 suites. Each test names the class it attacks.

Real transports are used where the class is about the network itself (DNS, timeout against a local hanging server).
"""
import json
import socket
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from modules.usie import certify as C
from modules.usie import http as H
from modules.usie import router as R
from modules.usie.selfcheck import ALL_OK, POST, Fake, verified
from modules.usie.store import Store
from .test_store_common import _data  # noqa: F401

ARC = verified(("arctic_shift", "retrieve_by_id", C.VERIFIED), ("arctic_shift", "search_subreddit", C.VERIFIED))


@pytest.fixture(autouse=True)
def _nosleep(monkeypatch):
    monkeypatch.setattr(H.time, "sleep", lambda s: None)


def _body(obj):
    return json.dumps(obj).encode()


def test_dns_failure_real_transport_is_transport_not_data():
    r = H.fetch("http://usie-no-such-host.invalid/x", provider="t", min_interval=0, retries=0, timeout=3)
    assert r.outcome == "TRANSPORT" and not r.ok and r.status is None


def test_timeout_real_server_that_hangs():
    class Hang(BaseHTTPRequestHandler):
        def do_GET(self):
            time.sleep(2)

        def log_message(self, *a):
            pass
    srv = HTTPServer(("127.0.0.1", 0), Hang)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        t0 = time.time()
        r = H.fetch(f"http://127.0.0.1:{srv.server_port}/", provider="t", min_interval=0, retries=0, timeout=0.4)
        assert r.outcome == "TRANSPORT" and time.time() - t0 < 1.8
    finally:
        srv.shutdown()


@pytest.mark.parametrize("status,outcome", [(401, "BLOCKED"), (403, "BLOCKED"), (429, "RATE_LIMITED"), (503, "UNAVAILABLE")])
def test_auth_limit_and_outage_statuses_fail_over_and_are_reported(status, outcome):
    two = verified(("arctic_shift", "retrieve_by_id", C.VERIFIED), ("fxtwitter", "retrieve_by_id", C.VERIFIED))
    tr = Fake(fail={"fxtwitter": status})
    r = R.run("retrieve", {"native_id": "20"}, platform="x", states=two, transport=tr, min_interval=0, store=Store())
    assert r["status"] == R.UNAVAILABLE and r["attempts"][0]["outcome"] == outcome
    assert r["attempts"][0]["provider"] == "fxtwitter"


def test_format_change_is_bad_payload_and_stores_nothing():
    st = Store()
    for broken in ({"data": "now-a-string"}, {"tweet": [1, 2]}, [1, 2, 3], {"unexpected": True}):
        tr = Fake(fail={"posts/": _body(broken)})
        r = R.run("retrieve", {"native_id": "1ya1a1g"}, platform="reddit", states=ARC, transport=tr, min_interval=0, store=st)
        assert r["status"] in (R.UNAVAILABLE, R.OK), r
        assert st.count() == 0, f"format change {broken!r} stored {st.count()} rows"
        assert not r.get("evidence_ids"), f"fabricated evidence from {broken!r}"


def test_partial_results_items_without_identity_are_dropped_not_invented():
    st = Store()
    tr = Fake(fail={"posts/": _body({"data": [POST, {"title": "no id"}, {"id": None}, "junk", 7]})})
    r = R.run("retrieve", {"native_id": "1ya1a1g"}, platform="reddit", states=ARC, transport=tr, min_interval=0, store=st)
    assert st.count() == 1 and r["evidence_ids"] == ["reddit:post:1ya1a1g"]


def test_duplicate_and_repeated_page_collapse_to_one_identity():
    st = Store()
    tr = Fake(fail={"posts/": _body({"data": [POST, POST, dict(POST)]})})
    R.run("retrieve", {"native_id": "1ya1a1g"}, platform="reddit", states=ARC, transport=tr, min_interval=0, store=st, use_cache=False)
    R.run("retrieve", {"native_id": "1ya1a1g"}, platform="reddit", states=ARC, transport=tr, min_interval=0, store=st, use_cache=False)  # same page again (broken pagination)
    assert st.count() == 1 and len(st.provenance("reddit:post:1ya1a1g")) == 6


def test_missing_metadata_is_absent_not_zero():
    st = Store()
    bare = {"id": "abc123", "subreddit": "smallbusiness"}
    tr = Fake(fail={"posts/": _body({"data": [bare]})})
    R.run("retrieve", {"native_id": "abc123"}, platform="reddit", states=ARC, transport=tr, min_interval=0, store=st)
    rec = st.get("reddit:post:abc123")
    assert rec["author_hash"] is None and rec["created_utc"] is None
    assert not rec["metrics"], f"absent metrics became {rec['metrics']}"


def test_ambiguous_identity_without_platform_is_refused_before_any_request():
    tr = Fake()
    r = R.run("retrieve", {"native_id": "20"}, states=ALL_OK, transport=tr, min_interval=0, store=Store())
    assert r["status"] in (R.REFUSED, R.UNAVAILABLE) and not tr.calls, "an id with no platform must not be guessed"


def test_corrupt_cache_entry_is_a_miss_not_a_crash():
    st = Store()
    R.run("retrieve", {"native_id": "1ya1a1g"}, platform="reddit", states=ARC, transport=Fake(), min_interval=0, store=st)
    st.db.execute("UPDATE query_cache SET evidence_ids='{{not json'")
    st.db.commit()
    tr = Fake()
    r = R.run("retrieve", {"native_id": "1ya1a1g"}, platform="reddit", states=ARC, transport=tr, min_interval=0, store=st)
    assert r["status"] == R.OK and tr.calls, "corrupt cache must fall through to a real request"


def test_corrupt_evidence_row_does_not_poison_other_reads():
    st = Store()
    R.run("retrieve", {"native_id": "1ya1a1g"}, platform="reddit", states=ARC, transport=Fake(), min_interval=0, store=st)
    st.db.execute("INSERT INTO evidence(evidence_id,platform,kind,record,first_acquired,last_verified) VALUES('reddit:post:bad','reddit','post','{{oops','x','x')")
    st.db.commit()
    e = R.enrich(["reddit:post:bad", "reddit:post:1ya1a1g"], store=st)
    assert [r["evidence_id"] for r in e["enriched"]] == ["reddit:post:1ya1a1g"] and "reddit:post:bad" in e["missing"] + [x.get("evidence_id") for x in e.get("corrupt", [])]


def test_concurrent_failures_keep_store_and_ledger_consistent():
    st_path = H.data_dir() / "evidence.sqlite"
    errors = []

    def worker(i):
        try:
            tr = Fake(fail={"fxtwitter": 503}) if i % 2 else Fake()
            s = Store(st_path)
            R.run("retrieve", {"native_id": "1ya1a1g"}, platform="reddit", states=ARC, transport=tr, min_interval=0, store=s, use_cache=False)
            s.close()
        except Exception as e:  # noqa: BLE001 - the point is to see any
            errors.append(repr(e))
    ts = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert not errors, errors
    s = Store(st_path)
    assert s.count() == 1 and len(s.provenance("reddit:post:1ya1a1g")) == 8
    for line in (H.data_dir() / "requests.jsonl").read_text().splitlines():
        json.loads(line)


def test_semantically_wrong_but_valid_looking_answer_is_not_stored_as_the_requested_item():
    """Provider answers 200 + valid JSON for a different id: must not become evidence for the requested id."""
    st = Store()
    other = dict(POST, id="zzzzzzz", permalink="/r/other/comments/zzzzzzz/x/", subreddit="other")
    tr = Fake(fail={"posts/": _body({"data": [other]})})
    r = R.run("retrieve", {"native_id": "1ya1a1g"}, platform="reddit", states=ARC, transport=tr, min_interval=0, store=st)
    assert "reddit:post:1ya1a1g" not in (r.get("evidence_ids") or []) and st.get("reddit:post:1ya1a1g") is None
    assert r["status"] != R.OK or r.get("evidence_ids") == [], "a mismatching answer must not read as success"


def test_community_results_from_another_subreddit_are_excluded_and_flagged():
    other = dict(POST, id="zzzzzzz", subreddit="politics", permalink="/r/politics/comments/zzzzzzz/x/")
    tr = Fake(fail={"posts/": _body({"data": [POST, other]})})
    r = R.run("community", {"subreddit": "smallbusiness"}, states=ARC, transport=tr, min_interval=0, store=Store())
    ids = [c["evidence_id"] for c in r["candidates"]]
    assert ids == ["reddit:post:1ya1a1g"], ids
    assert r["status"] == R.DEGRADED and "off-target" in r["reason"]


def test_stale_content_not_reused_after_invalidation():
    st = Store()
    R.run("retrieve", {"native_id": "1ya1a1g"}, platform="reddit", states=ARC, transport=Fake(), min_interval=0, store=st)
    st.invalidate("reddit:post:1ya1a1g", "edited upstream")
    tr = Fake()
    R.run("retrieve", {"native_id": "1ya1a1g"}, platform="reddit", states=ARC, transport=tr, min_interval=0, store=st)
    assert tr.calls


def test_killed_flywheel_cycle_resumes_without_repeating_finished_trials():
    from modules.usie import yieldlab as Y
    topics = [{"id": f"t{i}", "subreddit": "s", "terms": ["invoice"]} for i in range(3)]
    calls = []

    def cand(i):
        return {"evidence_id": f"reddit:post:{i}", "url": "u", "snippet": "invoice problem", "author_hash": i, "traceable": True, "created_utc": 1}

    def rq(tp, intent, st):
        calls.append((tp["id"], st["strategy"]))
        if len(calls) == 5:
            raise KeyboardInterrupt("killed")
        return {"requests": 1, "status": "OK", "candidates": [cand(f"{tp['id']}{st['strategy']}")]}
    with pytest.raises(KeyboardInterrupt):
        Y.run_cycle(topics, ["problems"], rq, "resume-test", require_committed_rule=False)
    first = list(calls)
    calls.clear()

    def rq2(tp, intent, st):
        calls.append((tp["id"], st["strategy"]))
        return {"requests": 1, "status": "OK", "candidates": [cand(f"{tp['id']}{st['strategy']}")]}
    rec = Y.run_cycle(topics, ["problems"], rq2, "resume-test", require_committed_rule=False)
    assert len(first) == 5 and not (set(calls) & set(first[:4])), "finished trials were asked again"
    assert rec["trials"] == len(first) - 1 + len(calls) and not list(H.data_dir().glob("cycle-*.partial.jsonl"))
