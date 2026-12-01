"""Error and degraded-state validation (gate G15): every failure reaches the caller as a named state, never as empty-looking success."""
import json
import subprocess
import sys

import pytest

from modules.usie import certify as C
from modules.usie import http as H
from modules.usie import router as R
from modules.usie.selfcheck import ALL_OK, Fake, verified
from modules.usie.store import Store
from .test_store_common import _data  # noqa: F401


@pytest.fixture(autouse=True)
def _nosleep(monkeypatch):
    monkeypatch.setattr(H.time, "sleep", lambda s: None)


def test_no_certified_provider_is_unavailable_with_reasons_not_empty_success():
    r = R.run("search", {"query": "invoices"}, states=ALL_OK, transport=Fake(), min_interval=0)
    assert r["status"] == R.UNAVAILABLE and r["degraded"] and r["requests"] == 0 and "no certified provider" in r["reason"]
    assert "candidates" not in r


def test_unknown_or_expired_certificate_is_not_used():
    st = verified(("fxtwitter", "retrieve_by_id", C.UNKNOWN))
    r = R.run("retrieve", {"native_id": "20"}, platform="x", states=st, transport=Fake(), min_interval=0, store=Store())
    assert r["status"] == R.UNAVAILABLE and r["requests"] == 0


def test_degraded_provider_answers_only_when_allowed_and_is_flagged():
    st = verified(("fxtwitter", "retrieve_by_id", C.DEGRADED))
    assert R.run("retrieve", {"native_id": "20"}, platform="x", states=st, transport=Fake(), min_interval=0, store=Store())["status"] == R.UNAVAILABLE
    r = R.run("retrieve", {"native_id": "20"}, platform="x", states=st, transport=Fake(), min_interval=0, store=Store(), allow_degraded=True)
    assert r["status"] == R.DEGRADED and r["degraded"] and r["evidence_ids"]


def test_missing_arguments_are_refused_before_any_request():
    for op, args in (("community", {}), ("historical", {"subreddit": "a"}), ("retrieve", {}), ("search", {})):
        tr = Fake()
        r = R.run(op, args, states=ALL_OK, transport=tr, min_interval=0, store=Store())
        assert r["status"] == R.REFUSED and not tr.calls


def test_unknown_operation_is_refused():
    assert R.run("scrape_everything", {})["status"] == R.REFUSED


def test_enrich_reports_missing_ids_instead_of_inventing_them():
    st = Store()
    e = R.enrich(["reddit:post:nope"], store=st)
    assert e["status"] == R.UNAVAILABLE and e["missing"] == ["reddit:post:nope"] and e["requests"] == 0


def test_removed_or_deleted_content_is_flagged_not_hidden():
    class Gone(Fake):
        def __call__(self, url, h, t, m):
            body = {"data": [{"id": "dead1", "subreddit": "x", "title": "[deleted]", "selftext": "[removed]", "author": "[deleted]"}]}
            return 200, {"content-type": "application/json"}, json.dumps(body).encode()
    st = Store()
    r = R.run("retrieve", {"native_id": "dead1"}, platform="reddit", states=ALL_OK, transport=Gone(), min_interval=0, store=st)
    assert st.get(r["evidence_ids"][0])["flags"]["removed_or_deleted"] is True


def test_cli_exit_codes_distinguish_ok_unavailable_and_usage():
    env_run = lambda *a: subprocess.run([sys.executable, "-m", "modules.usie.cli", *a], capture_output=True, text=True, timeout=60)
    assert env_run("retrieve").returncode == 2
    assert env_run("bogus").returncode == 2
    out = env_run("search", "--query", "invoices")
    assert out.returncode == 1 and json.loads(out.stdout)["status"] == "UNAVAILABLE"
