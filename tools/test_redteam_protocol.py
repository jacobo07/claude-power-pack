#!/usr/bin/env python3
"""H1 done-gate -- modules/sqi/redteam_protocol.py.

Hermetic by construction: every ledger-touching gate points `ledger_path` at a
temp file. `extract_claims` is tested against both a synthetic fixture and one
real sealed SQI dataset (read-only) to prove it actually parses production
FINAL LAW text, not just a fixture shaped to pass.

    python tools/test_redteam_protocol.py

Exit 0 when every gate passes, 1 otherwise.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from modules.sqi import redteam_protocol as R  # noqa: E402

_passes: list[str] = []
_fails: list[str] = []


def _ok(gate: str, evidence: str) -> None:
    _passes.append(f"  OK   {gate}: {evidence}")


def _fail(gate: str, diagnostic: str) -> None:
    _fails.append(f"  FAIL {gate}: {diagnostic}")


_FIXTURE_DATASET = """\
Some preamble prose that is not inside any Part.

PART I — The First Principle

Body prose for Part I, several sentences describing the mechanism in detail
so that a reader understands the invariant before the law is stated.

PART I FINAL LAW

A gate that has never been observed to refuse is indistinguishable from one
that is not connected.

PART II — The Second Principle

More body prose here, describing a second, unrelated mechanism at length.

PART II FINAL LAW

An increase requires nothing, and a decrease fails the build.
"""

# DAIF's own convention: inline, one dense-prose line, no blank-line paragraph.
# A parser tuned only to the SQI fixture above missed this shape on the first
# real run against daif_03_fidelity_loss_v1.txt -- 0 claims extracted from a
# 20-Part dataset. This fixture locks the fix in.
_FIXTURE_DATASET_INLINE = """\
PART I — Some Principle

Body prose for Part I.

PART I FINAL LAW. Compilation without a fidelity gate is summarization \
wearing a compiler's costume, and a compilation that cannot demonstrate its \
fidelity does not ship.

PART II — Another Principle

Body prose for Part II.

PART II FINAL LAW. An unmeasured dimension is a failed dimension.
"""


def test_extract_claims_inline_convention() -> None:
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "fixture_inline.txt"
        p.write_text(_FIXTURE_DATASET_INLINE, encoding="utf-8")
        claims = R.extract_claims(p)
        if (len(claims) == 2 and claims[0].part == "I" and claims[1].part == "II"
                and claims[0].text.startswith("Compilation without a fidelity gate")
                and claims[1].text == "An unmeasured dimension is a failed dimension."):
            _ok("V-REDTEAM-EXTRACT-INLINE", f"2 inline-style claims extracted: "
                                              f"{[c.text[:30] for c in claims]}")
        else:
            _fail("V-REDTEAM-EXTRACT-INLINE", f"claims={[(c.part, c.text[:40]) for c in claims]}")


def test_extract_claims_real_daif_dataset() -> None:
    """Read-only against the real DAIF-03 dataset that exposed the inline-
    convention bug on first run -- must extract all 8 Parts' worth of claims."""
    real = REPO / "vault" / "knowledge_base" / "d2a_fabric" / "daif_03_fidelity_loss_v1.txt"
    if not real.is_file():
        _fail("V-REDTEAM-EXTRACT-REAL-DAIF", f"fixture dataset not found: {real}")
        return
    claims = R.extract_claims(real)
    if len(claims) >= 8 and all(c.text.strip() for c in claims):
        _ok("V-REDTEAM-EXTRACT-REAL-DAIF", f"{len(claims)} FINAL LAW claims extracted from the "
                                             f"real DAIF-03 dataset (inline convention), all non-empty")
    else:
        _fail("V-REDTEAM-EXTRACT-REAL-DAIF", f"count={len(claims)}")


def test_extract_claims_fixture() -> None:
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "fixture_dataset.txt"
        p.write_text(_FIXTURE_DATASET, encoding="utf-8")
        claims = R.extract_claims(p)
        if (len(claims) == 2 and claims[0].part == "I" and claims[1].part == "II"
                and "never been observed to refuse" in claims[0].text
                and "An increase requires nothing" in claims[1].text):
            _ok("V-REDTEAM-EXTRACT-FIXTURE", f"2 claims extracted, Parts {[c.part for c in claims]}")
        else:
            _fail("V-REDTEAM-EXTRACT-FIXTURE", f"claims={[(c.part, c.text[:40]) for c in claims]}")


def test_extract_claims_real_dataset() -> None:
    """Read-only against a real sealed SQI dataset -- proves the parser works
    on production text, not just a fixture shaped to pass."""
    real = REPO / "vault" / "knowledge_base" / "sqi" / "sqi_00_constitution_v1.txt"
    if not real.is_file():
        _fail("V-REDTEAM-EXTRACT-REAL", f"fixture dataset not found: {real}")
        return
    claims = R.extract_claims(real)
    if len(claims) == 20 and all(c.text.strip() for c in claims):
        _ok("V-REDTEAM-EXTRACT-REAL", f"20 FINAL LAW claims extracted from the real sqi_00 "
                                        f"constitution, all non-empty")
    else:
        _fail("V-REDTEAM-EXTRACT-REAL", f"count={len(claims)}")


def test_extract_claims_missing_file() -> None:
    claims = R.extract_claims(Path("Z:/does/not/exist.txt"))
    if claims == []:
        _ok("V-REDTEAM-EXTRACT-FAILOPEN", "missing file -> [] , no exception")
    else:
        _fail("V-REDTEAM-EXTRACT-FAILOPEN", f"claims={claims}")


def _refuted_artifact(**overrides) -> R.RedTeamArtifact:
    base = dict(
        dataset="ds", part="I", claim="a claim",
        verdict=R.REFUTED, counter_example="the gate is silent here",
        invariant="a general rule", transferable_pattern="generalizes to X",
        routing_decision="hard_rule", evidence_citation="modules/foo.py:42",
        submitted_by="test",
    )
    base.update(overrides)
    return R.RedTeamArtifact(**base)


def test_validate_refuted_requires_citation() -> None:
    bad = _refuted_artifact(evidence_citation="no line number here")
    v = R.validate_artifact(bad)
    if not v.ok and "evidence_citation" in " ".join(v.missing_fields):
        _ok("V-REDTEAM-VALIDATE-CITATION", f"REFUTED without path:line rejected: {v.missing_fields}")
    else:
        _fail("V-REDTEAM-VALIDATE-CITATION", f"ok={v.ok} missing={v.missing_fields}")


def test_validate_refuted_complete_passes() -> None:
    good = _refuted_artifact()
    v = R.validate_artifact(good)
    if v.ok and not v.missing_fields:
        _ok("V-REDTEAM-VALIDATE-REFUTED-OK", "complete REFUTED artifact validates clean")
    else:
        _fail("V-REDTEAM-VALIDATE-REFUTED-OK", f"ok={v.ok} missing={v.missing_fields}")


def test_validate_survived_requires_note() -> None:
    bare = R.RedTeamArtifact(dataset="ds", part="I", claim="a claim", verdict=R.SURVIVED)
    v = R.validate_artifact(bare)
    if not v.ok and any("note" in m for m in v.missing_fields):
        _ok("V-REDTEAM-VALIDATE-SURVIVED-NOTE", f"bare SURVIVED (no note) rejected: {v.missing_fields}")
    else:
        _fail("V-REDTEAM-VALIDATE-SURVIVED-NOTE", f"ok={v.ok} missing={v.missing_fields}")


def test_validate_unknown_verdict_rejected() -> None:
    bad = R.RedTeamArtifact(dataset="ds", part="I", claim="x", verdict="MADE_UP_VERDICT")
    v = R.validate_artifact(bad)
    if not v.ok and "verdict" in v.missing_fields:
        _ok("V-REDTEAM-VALIDATE-BADVERDICT", "unrecognized verdict string rejected")
    else:
        _fail("V-REDTEAM-VALIDATE-BADVERDICT", f"ok={v.ok} missing={v.missing_fields}")


def test_record_and_load_roundtrip() -> None:
    with tempfile.TemporaryDirectory() as td:
        ledger = Path(td) / "ledger.jsonl"
        good = _refuted_artifact(dataset="dsA")
        ok = R.record_verdict(good, ledger_path=ledger)
        rows = R.load_ledger(ledger_path=ledger)
        if ok and len(rows) == 1 and rows[0]["dataset"] == "dsA" and rows[0]["verdict"] == R.REFUTED:
            _ok("V-REDTEAM-RECORD-ROUNDTRIP", f"recorded=True, 1 row read back: {rows[0]['dataset']}")
        else:
            _fail("V-REDTEAM-RECORD-ROUNDTRIP", f"ok={ok} rows={rows}")


def test_record_refuses_malformed() -> None:
    with tempfile.TemporaryDirectory() as td:
        ledger = Path(td) / "ledger.jsonl"
        malformed = _refuted_artifact(counter_example="")  # missing required field
        ok = R.record_verdict(malformed, ledger_path=ledger)
        rows = R.load_ledger(ledger_path=ledger)
        if not ok and rows == []:
            _ok("V-REDTEAM-RECORD-REJECTS-MALFORMED", "malformed artifact NOT written to ledger")
        else:
            _fail("V-REDTEAM-RECORD-REJECTS-MALFORMED", f"ok={ok} rows={rows}")


def test_load_ledger_corrupt_line_skipped() -> None:
    with tempfile.TemporaryDirectory() as td:
        ledger = Path(td) / "ledger.jsonl"
        R.record_verdict(_refuted_artifact(dataset="dsGood"), ledger_path=ledger)
        with ledger.open("a", encoding="utf-8") as fh:
            fh.write("{ not json\n")
        rows = R.load_ledger(ledger_path=ledger)
        if len(rows) == 1 and rows[0]["dataset"] == "dsGood":
            _ok("V-REDTEAM-LOAD-CORRUPT-SKIP", "corrupt line skipped, valid row survives")
        else:
            _fail("V-REDTEAM-LOAD-CORRUPT-SKIP", f"rows={rows}")


def test_load_ledger_missing_file() -> None:
    rows = R.load_ledger(ledger_path=Path("Z:/does/not/exist.jsonl"))
    if rows == []:
        _ok("V-REDTEAM-LOAD-MISSING", "missing ledger file -> [], no exception")
    else:
        _fail("V-REDTEAM-LOAD-MISSING", f"rows={rows}")


def test_summarize_counts() -> None:
    with tempfile.TemporaryDirectory() as td:
        ledger = Path(td) / "ledger.jsonl"
        R.record_verdict(_refuted_artifact(dataset="dsA"), ledger_path=ledger)
        R.record_verdict(
            R.RedTeamArtifact(dataset="dsA", part="II", claim="x", verdict=R.SURVIVED,
                               note="checked, holds"), ledger_path=ledger)
        R.record_verdict(
            R.RedTeamArtifact(dataset="dsB", part="I", claim="y", verdict=R.INCONCLUSIVE,
                               note="could not determine"), ledger_path=ledger)
        rows = R.load_ledger(ledger_path=ledger)
        s = R.summarize(rows)
        if (s["total"] == 3 and s["by_verdict"].get(R.REFUTED) == 1
                and s["by_verdict"].get(R.SURVIVED) == 1
                and s["by_dataset"]["dsA"][R.REFUTED] == 1):
            _ok("V-REDTEAM-SUMMARIZE", f"total=3, by_verdict={s['by_verdict']}")
        else:
            _fail("V-REDTEAM-SUMMARIZE", f"{s}")


def test_prompt_contains_claim_text() -> None:
    claim = R.Claim(dataset="ds", part="I", text="the exact claim text")
    prompt = R.redteam_prompt(claim)
    if "the exact claim text" in prompt and "REDTEAM_REFUTED" in prompt:
        _ok("V-REDTEAM-PROMPT", "prompt embeds the claim text and the verdict vocabulary")
    else:
        _fail("V-REDTEAM-PROMPT", f"prompt={prompt[:120]!r}")


def main() -> int:
    for fn in (
        test_extract_claims_fixture,
        test_extract_claims_inline_convention,
        test_extract_claims_real_dataset,
        test_extract_claims_real_daif_dataset,
        test_extract_claims_missing_file,
        test_validate_refuted_requires_citation,
        test_validate_refuted_complete_passes,
        test_validate_survived_requires_note,
        test_validate_unknown_verdict_rejected,
        test_record_and_load_roundtrip,
        test_record_refuses_malformed,
        test_load_ledger_corrupt_line_skipped,
        test_load_ledger_missing_file,
        test_summarize_counts,
        test_prompt_contains_claim_text,
    ):
        fn()

    for line in _passes:
        print(line)
    for line in _fails:
        print(line)

    total = len(_passes) + len(_fails)
    print(f"\nREDTEAM_PASS={len(_passes)}/{total}  threshold={total}/{total}")
    return 1 if _fails else 0


if __name__ == "__main__":
    sys.exit(main())
