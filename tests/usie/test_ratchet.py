"""Baseline Ratchet (contract s23): every promoted dimension has a transfer test on a foreign subject, and each test can fail."""
import json

import pytest

from modules.usie import certify as C
from modules.usie import ratchet as R


def test_every_dimension_inherits():
    assert R.check(verbose=False) == 0


@pytest.mark.parametrize("dim", sorted(R.TRANSFER))
def test_transfer_test_passes(dim):
    ok, detail = R.TRANSFER[dim]()
    assert ok, detail


def test_dimension_list_and_tests_cannot_drift(tmp_path, monkeypatch):
    doc = R.load()
    doc["promoted"].append({"id": "invented", "level": "UNIVERSAL", "evidence": "x"})
    f = tmp_path / "d.json"
    f.write_text(json.dumps(doc))
    monkeypatch.setattr(R, "DIMENSIONS", f)
    assert R.check(verbose=False) == 1


def test_every_level_is_used():
    assert {d["level"] for d in R.load()["promoted"]} == set(R.LEVELS)


# Mutants: break the mechanism a dimension names and the transfer test must notice (otherwise it proves nothing).
def test_freshness_transfer_catches_ttl_mutant(monkeypatch):
    monkeypatch.setattr(C, "effective_state", lambda cert, cap, now=None: (cert["capabilities"][cap]["state"], "") if cert else (C.UNKNOWN, ""))
    assert R.t_freshness()[0] is False


def test_upstream_transfer_catches_wrapper_counting(monkeypatch):
    monkeypatch.setattr(C, "independent_groups", lambda ids, up: [[i] for i in ids])
    assert R.t_upstream()[0] is False


def test_blind_instrument_transfer_catches_absence_claim(monkeypatch):
    real = C.certify_capability
    def mutant(spec, cap, now=None):
        r = real(spec, cap, now)
        if r["state"] == C.DEGRADED:
            r["state"], r["reason"] = C.VERIFIED, "nothing found"
        return r
    monkeypatch.setattr(C, "certify_capability", mutant)
    assert R.t_blind_instrument()[0] is False


def test_discoverability_transfer_fails_without_the_family_file(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "ROOT", tmp_path)
    assert R.t_discoverability()[0] is False
