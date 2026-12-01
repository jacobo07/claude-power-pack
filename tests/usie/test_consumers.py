"""Phase 7 (G12/G13): consumer exports. Both poles: dimension honesty, no author leakage, UDIE schema acceptance."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from modules.usie import demand as D
from modules.usie.store import Store

SECRET_AUTHOR = "ab12cd34ef567890"


def rec(i, title, text, platform="reddit"):
    return {"evidence_id": f"{platform}:post:{i}", "platform": platform, "kind": "post", "epistemic": "OBSERVED",
            "provider": "arctic_shift", "method": "retrieve", "query": "q", "title": title, "text": text,
            "url": f"https://www.reddit.com/r/x/comments/{i}/", "acquired_at": "2026-12-01T10:00:00+00:00",
            "created_utc": 1796000000, "raw_sha256": "a" * 64, "author_hash": SECRET_AUTHOR,
            "metrics": {"score": 9999}, "flags": {}}


@pytest.fixture()
def store(tmp_path):
    s = Store(tmp_path / "e.sqlite")
    s.put(rec("1", "I wish there was a tool for invoicing", "need software, too expensive"), investigation="inv")
    s.put(rec("2", "New AI trend lately", "started using it"), investigation="inv")
    s.put(rec("3", "removed one", "[removed]"), investigation="inv")
    s.put(rec("4", "other investigation", "need a tool"), investigation="other")
    yield s
    s.close()


def test_dimensions_distinct_and_unobservable_ones_unknown(store):
    p = D.export_udie(store, "t1", "inv")["demand_profile"]
    assert set(p) == set(D.DIMENSIONS)
    for d in ("search", "latent", "geographic"):
        assert p[d]["status"] == "UNKNOWN" and p[d]["n_items"] == 0 and p[d]["caveat"]
    assert p["unmet"]["n_items"] == 1 and p["emerging"]["n_items"] == 1
    assert p["conversational"]["n_items"] == 2          # removed post is not counted
    assert "TALK" in p["transactional"]["caveat"] and "not transactions" in p["transactional"]["caveat"]


def test_empty_is_unknown_not_zero(store):
    out = D.export_udie(store, "t1", "nope")
    assert out["status"] == "EMPTY" and all(v["status"] == "UNKNOWN" for v in out["demand_profile"].values())


def test_no_author_and_no_market_estimate_leak(store):
    blob = json.dumps([D.export_udie(store, "t1", "inv"), D.export_copy(store, "inv")])
    assert SECRET_AUTHOR not in blob and "author" not in blob.lower().replace("author-free", "")
    assert "market_size" not in blob and "9999" in blob   # engagement carried raw, never converted


def test_platform_bias_recorded(store):
    b = D.export_udie(store, "t1", "inv")["platform_bias"]
    assert b["platforms_in_sample"] == ["reddit"] and "not the general population" in b["population"]


def test_reuse_between_investigations_is_by_evidence_id(store):
    a = {i["url"] for i in D.export_udie(store, "t1", "inv")["items"]}
    b = {i["url"] for i in D.export_udie(store, "t1", "other")["items"]}
    assert a.isdisjoint(b) and len(D.export_udie(store, "t1")["items"]) == 4


def test_copy_themes_are_hypotheses(store):
    c = D.export_copy(store, "inv")
    assert all(t["status"] == "HYPOTHESIS_INPUT" for t in c["themes"].values())
    assert "verify before any commercial claim" in c["use"]


def test_bad_tenant_refused(store):
    with pytest.raises(ValueError):
        D.export_udie(store, "Bad Tenant!")


UDIE = Path.home() / "missions" / "udie"
UDIE_PY = UDIE / ".venv" / "bin" / "python"


@pytest.mark.skipif(not UDIE_PY.is_file(), reason="UDIE checkout absent")
def test_udie_schema_accepts_export(store):
    """Read-only, out of process: UDIE's own SignalItem validates our items (we never import UDIE into PP)."""
    items = D.export_udie(store, "t1", "inv")["items"]
    code = ("import sys,json\nsys.path.insert(0,sys.argv[1])\n"
            "from geo_seo_os.demand.signals.model import SignalItem\n"
            "[SignalItem(**i) for i in json.load(sys.stdin)]\nprint('ok')")
    r = subprocess.run([str(UDIE_PY), "-I", "-c", code, str(UDIE / "src")], input=json.dumps(items),
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and r.stdout.strip() == "ok", r.stderr[-400:]
    bad = dict(items[0], extra_field=1)
    r2 = subprocess.run([str(UDIE_PY), "-I", "-c", code, str(UDIE / "src")], input=json.dumps([bad]),
                        capture_output=True, text=True, timeout=60)
    assert r2.returncode != 0          # negative control: the validator can say no
