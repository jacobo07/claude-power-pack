#!/usr/bin/env python3
"""B1 done-gate -- modules/frontier_intelligence/corpus_roi.py.

Hermetic by construction: every gate builds its own temp repo tree (a fake
vault/knowledge_base/<corpus>/ + modules/ + tools/) and points `repo_root` at
it. Nothing under the real repo's vault/knowledge_base is read or written,
except the two `probe_liveness=False`-free gates that intentionally check the
real D1 Liveness Ledger integration (read-only, no global state written).

    python tools/test_corpus_roi.py

Exit 0 when every gate passes, 1 otherwise.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from modules.frontier_intelligence import corpus_roi as C  # noqa: E402

_passes: list[str] = []
_fails: list[str] = []


def _ok(gate: str, evidence: str) -> None:
    _passes.append(f"  OK   {gate}: {evidence}")


def _fail(gate: str, diagnostic: str) -> None:
    _fails.append(f"  FAIL {gate}: {diagnostic}")


def _make_repo(tmp: Path, *, corpus_dir: str, corpus_text: str,
                citing_files: dict[str, str]) -> Path:
    """Build a minimal fake repo: vault/knowledge_base/<corpus_dir>/ with one
    file, plus whatever citing_files (relative path -> content) are given
    elsewhere in the tree (other corpora, modules/, tools/)."""
    kb = tmp / "vault" / "knowledge_base" / corpus_dir
    kb.mkdir(parents=True, exist_ok=True)
    (kb / "seed.txt").write_text(corpus_text, encoding="utf-8")
    for rel, content in citing_files.items():
        p = tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    return tmp


_TEST_REGISTRY = {
    "widget": {"dir": "widget_corpus", "patterns": [r"\bWIDGET\b"], "liveness_id": None},
}


def test_word_count_hermetic() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        _make_repo(tmp, corpus_dir="widget_corpus", corpus_text="one two three four five",
                   citing_files={})
        rep = C.compute_corpus_roi("widget", repo_root=tmp, registry=_TEST_REGISTRY,
                                    probe_liveness=False)
        if rep.word_count == 5 and rep.measured:
            _ok("V-ROI-WORDCOUNT", f"word_count={rep.word_count} on a 5-word seed file")
        else:
            _fail("V-ROI-WORDCOUNT", f"word_count={rep.word_count} measured={rep.measured}")


def test_citation_count_and_exclusion() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        _make_repo(
            tmp, corpus_dir="widget_corpus", corpus_text="WIDGET appears here too",
            citing_files={
                "vault/knowledge_base/sibling/note.md": "See WIDGET-00 and WIDGET-01 for detail.",
                "modules/some_module.py": "# refers to WIDGET in a comment",
                "tools/some_tool.py": "no reference here",
            },
        )
        rep = C.compute_corpus_roi("widget", repo_root=tmp, registry=_TEST_REGISTRY,
                                    probe_liveness=False)
        # 2 hits in sibling/note.md (WIDGET-00, WIDGET-01) + 1 in modules/some_module.py = 3.
        # The corpus's OWN seed.txt ("WIDGET appears here too") must be excluded.
        if rep.citation_count == 3 and "vault/knowledge_base/widget_corpus/seed.txt" not in rep.citing_files:
            _ok("V-ROI-CITATIONS", f"citation_count={rep.citation_count}, own dir excluded, "
                                    f"files={rep.citing_files}")
        else:
            _fail("V-ROI-CITATIONS", f"citation_count={rep.citation_count} files={rep.citing_files}")


def test_word_boundary_no_substring_false_positive() -> None:
    """SQI's own GMV/ROAS/CAC lesson: a naive substring scan manufactures
    findings. `WIDGETRY` must not count as a WIDGET citation."""
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        _make_repo(
            tmp, corpus_dir="widget_corpus", corpus_text="seed",
            citing_files={"vault/knowledge_base/sibling/note.md": "WIDGETRY and widgetsomething"},
        )
        rep = C.compute_corpus_roi("widget", repo_root=tmp, registry=_TEST_REGISTRY,
                                    probe_liveness=False)
        if rep.citation_count == 0:
            _ok("V-ROI-WORDBOUNDARY", "WIDGETRY / widgetsomething correctly NOT counted "
                                       "as a WIDGET citation (word-boundary match)")
        else:
            _fail("V-ROI-WORDBOUNDARY", f"substring false-positive: citation_count={rep.citation_count}")


def test_ratio_and_ranking() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        registry = {
            "widget": {"dir": "widget_corpus", "patterns": [r"\bWIDGET\b"], "liveness_id": None},
            "gadget": {"dir": "gadget_corpus", "patterns": [r"\bGADGET\b"], "liveness_id": None},
        }
        kb = tmp / "vault" / "knowledge_base"
        (kb / "widget_corpus").mkdir(parents=True)
        (kb / "widget_corpus" / "seed.txt").write_text(" ".join(["w"] * 1000), encoding="utf-8")
        (kb / "gadget_corpus").mkdir(parents=True)
        (kb / "gadget_corpus" / "seed.txt").write_text(" ".join(["g"] * 1000), encoding="utf-8")
        (kb / "citer").mkdir(parents=True)
        # WIDGET cited once per 1000 words = 1.0/1k; GADGET cited 5x = 5.0/1k.
        (kb / "citer" / "note.md").write_text("WIDGET " + " ".join(["GADGET"] * 5), encoding="utf-8")
        reports = C.rank_all(repo_root=tmp, registry=registry, probe_liveness=False)
        if (len(reports) == 2 and reports[0].corpus_id == "gadget"
                and reports[0].citations_per_1k_words > reports[1].citations_per_1k_words):
            _ok("V-ROI-RANKING", f"gadget ({reports[0].citations_per_1k_words}/1k) ranks above "
                                   f"widget ({reports[1].citations_per_1k_words}/1k), as the fixture requires")
        else:
            _fail("V-ROI-RANKING", f"{[(r.corpus_id, r.citations_per_1k_words) for r in reports]}")


def test_failopen_unknown_corpus() -> None:
    rep = C.compute_corpus_roi("does-not-exist", registry=_TEST_REGISTRY, probe_liveness=False)
    if not rep.measured and rep.word_count == 0 and "unknown corpus_id" in rep.note:
        _ok("V-ROI-FAILOPEN-UNKNOWN", f"unregistered corpus -> honest zeroed report: {rep.note!r}")
    else:
        _fail("V-ROI-FAILOPEN-UNKNOWN", f"measured={rep.measured} note={rep.note!r}")


def test_failopen_missing_corpus_dir() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        (tmp / "vault" / "knowledge_base").mkdir(parents=True)
        rep = C.compute_corpus_roi("widget", repo_root=tmp, registry=_TEST_REGISTRY,
                                    probe_liveness=False)
        if not rep.measured and rep.word_count == 0 and rep.citation_count == 0:
            _ok("V-ROI-FAILOPEN-MISSINGDIR", "corpus directory absent -> zeroed, no exception")
        else:
            _fail("V-ROI-FAILOPEN-MISSINGDIR", f"word_count={rep.word_count} measured={rep.measured}")


def test_liveness_not_registered_deterministic() -> None:
    """A corpus with liveness_id=None must resolve deterministically WITHOUT
    touching the real D1 Liveness Ledger -- this path never calls audit()."""
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        _make_repo(tmp, corpus_dir="widget_corpus", corpus_text="seed", citing_files={})
        rep = C.compute_corpus_roi("widget", repo_root=tmp, registry=_TEST_REGISTRY,
                                    probe_liveness=True)  # liveness_id is None either way
        if rep.liveness_state == "NOT_REGISTERED":
            _ok("V-ROI-LIVENESS-UNREGISTERED", "liveness_id=None -> NOT_REGISTERED, no audit() call")
        else:
            _fail("V-ROI-LIVENESS-UNREGISTERED", f"liveness_state={rep.liveness_state}")


def test_liveness_probe_skippable() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        _make_repo(tmp, corpus_dir="widget_corpus", corpus_text="seed", citing_files={})
        rep = C.compute_corpus_roi("widget", repo_root=tmp, registry=_TEST_REGISTRY,
                                    probe_liveness=False)
        if rep.liveness_state == "SKIPPED":
            _ok("V-ROI-LIVENESS-SKIP", "probe_liveness=False -> SKIPPED, fully hermetic")
        else:
            _fail("V-ROI-LIVENESS-SKIP", f"liveness_state={rep.liveness_state}")


def test_real_registry_runs_clean() -> None:
    """Not hermetic by design: the one gate that proves the shipped
    CORPUS_REGISTRY actually runs against the real sealed corpora, per the
    STOP #1 plan's 'proven against the 8 existing corpora' requirement."""
    reports = C.rank_all(probe_liveness=False)
    measured = [r for r in reports if r.measured]
    if len(reports) == len(C.CORPUS_REGISTRY) and len(measured) == len(C.CORPUS_REGISTRY):
        top = reports[0]
        _ok("V-ROI-REAL-CORPORA", f"{len(measured)}/{len(reports)} real sealed corpora measured; "
                                    f"top={top.corpus_id} ratio={top.citations_per_1k_words}/1k")
    else:
        _fail("V-ROI-REAL-CORPORA", f"measured={len(measured)}/{len(reports)}")


def main() -> int:
    for fn in (
        test_word_count_hermetic,
        test_citation_count_and_exclusion,
        test_word_boundary_no_substring_false_positive,
        test_ratio_and_ranking,
        test_failopen_unknown_corpus,
        test_failopen_missing_corpus_dir,
        test_liveness_not_registered_deterministic,
        test_liveness_probe_skippable,
        test_real_registry_runs_clean,
    ):
        fn()

    for line in _passes:
        print(line)
    for line in _fails:
        print(line)

    total = len(_passes) + len(_fails)
    print(f"\nCORPUS_ROI_PASS={len(_passes)}/{total}  threshold={total}/{total}")
    return 1 if _fails else 0


if __name__ == "__main__":
    sys.exit(main())
