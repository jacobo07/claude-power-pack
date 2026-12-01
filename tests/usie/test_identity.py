"""Dedup and identity (contract s11, gate G10)."""
from modules.usie.store import Store
from .test_store_common import rec, _data  # noqa: F401


def test_same_item_from_two_providers_is_one_identity():
    s = Store()
    a = s.put(rec(provider="arctic_shift"))
    b = s.put(rec(native="t3_3YYR4M", provider="other_wrapper", method="search"))
    assert a["new"] and not b["new"] and s.count() == 1 and a["evidence_id"] == b["evidence_id"]


def test_prefix_and_case_collapse_but_kinds_do_not():
    s = Store()
    s.put(rec(native="abc"))
    s.put(rec(native="t3_ABC"))
    s.put(rec(native="abc", kind="comment"))
    assert s.count() == 2


def test_changed_content_bumps_revision():
    s = Store()
    s.put(rec(text="v1"))
    r = s.put(rec(text="v2"))
    assert r["changed"] and r["revision"] == 2 and s.count() == 1


def test_authors_hashed_and_stable_across_providers():
    a, b = rec(provider="p1"), rec(provider="p2")
    assert a["author_hash"] == b["author_hash"] and "someuser" not in str(a)
    assert "author_handle" not in a
